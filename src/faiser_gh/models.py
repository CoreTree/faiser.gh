"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .deployments import Deployment, Environment, Pages
    from .security import Security
    from .gists import Gist
    from .git import Git
    from .reactions import Reactions
    from .checks import CheckRun, CheckSuite, CombinedStatus
    from .activity import Event, Notification
    from .repo_admin import DeployKey, Hook
    from .actions import Actions
    from .orgs import Organization
    from .comments import IssueComment, IssueEvent
    from .labels import Label, Milestone
    from .releases import Release
    from .refs import Branch, Commit, Comparison, Tag
    from .contents import Content
    from .pulls import PullRequest, ReviewComment


class Resource:
    def __init__(self, requester: Requester, data: dict[str, Any]):
        self._r = requester
        self.raw = data

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_") or name == "raw":  # avoid recursion before __init__ ran
            raise AttributeError(name)
        try:
            return self.raw[name]
        except KeyError:
            raise AttributeError(f"{type(self).__name__} has no field {name!r}") from None

    def __eq__(self, other: object) -> bool:
        return type(self) is type(other) and self.raw.get("id") == other.raw.get("id")  # type: ignore[attr-defined]

    def __hash__(self) -> int:
        return hash((type(self), self.raw.get("id")))


class User(Resource):
    login: str
    id: int

    def __repr__(self) -> str:
        return f"User({self.login!r})"

    def repos(self, **params: Any) -> Iterator[Repository]:
        for item in self._r.paginate(f"/users/{self.login}/repos", params=params):
            yield Repository(self._r, item)

    def gists(self, since: str | None = None) -> Iterator[Gist]:
        from .gists import Gist

        for item in self._r.paginate(f"/users/{self.login}/gists", params={"since": since} if since else None):
            yield Gist(self._r, item)
    
    def starred(self, **params: Any) -> Iterator[Repository]:
        """``params``: ``sort`` (created/updated), ``direction``."""
        for item in self._r.paginate(f"/users/{self.login}/starred", params=params):
            yield Repository(self._r, item)

    def events(self, public_only: bool = False) -> Iterator[Event]:
        """What the user did. Your own private events show only when authenticated as you."""
        from .activity import Event

        path = f"/users/{self.login}/events" + ("/public" if public_only else "")
        for item in self._r.paginate(path, params={"per_page": 100}):
            yield Event(self._r, item)

    def received_events(self) -> Iterator[Event]:
        """The user's feed: activity of people and repos they follow or watch."""
        from .activity import Event

        for item in self._r.paginate(f"/users/{self.login}/received_events"):
            yield Event(self._r, item)
    
    def orgs(self) -> Iterator[Organization]:
        """The user's *public* organization memberships."""
        from .orgs import Organization

        for item in self._r.paginate(f"/users/{self.login}/orgs"):
            yield Organization(self._r, item)


class Repository(Resource):
    full_name: str
    name: str
    id: int

    def __repr__(self) -> str:
        return f"Repository({self.full_name!r})"

    @property
    def owner(self) -> User:
        return User(self._r, self.raw["owner"])

    @property
    def pages(self) -> Pages:
        """GitHub Pages settings and builds."""
        from .deployments import Pages

        return Pages(self._r, self.full_name)

    @property
    def security(self) -> Security:
        """Code-scanning, Dependabot and secret-scanning alerts; security settings; advisories."""
        from .security import Security

        return Security(self._r, self.full_name)

    @property
    def git(self) -> Git:
        """The low-level Git database: refs, blobs, trees, commits, tags."""
        from .git import Git

        return Git(self._r, self.full_name)

    @property
    def actions(self) -> Actions:
        """GitHub Actions: workflows, runs, jobs, artifacts, secrets, variables."""
        from .actions import Actions

        return Actions(self._r, self.full_name)

    def issues(self, state: str = "open", **params: Any) -> Iterator[Issue]:
        """Issues *and* pull requests, as GitHub's issues endpoint returns both."""
        for item in self._r.paginate(f"/repos/{self.full_name}/issues", params={"state": state, **params}):
            yield Issue(self._r, item)

    def issue(self, number: int) -> Issue:
        return Issue(self._r, self._r.json("GET", f"/repos/{self.full_name}/issues/{number}"))

    def create_issue(self, title: str, body: str | None = None, **fields: Any) -> Issue:
        payload = {"title": title, **fields}
        if body is not None:
            payload["body"] = body
        return Issue(self._r, self._r.json("POST", f"/repos/{self.full_name}/issues", json=payload))

    def license(self) -> dict[str, Any] | None:
        """The detected license file: ``license`` (key, spdx_id…), ``content`` (base64), ``path``.
        None if GitHub found no license."""
        from .errors import NotFound

        try:
            return self._r.json("GET", f"/repos/{self.full_name}/license")
        except NotFound:
            return None

    def community_profile(self) -> dict[str, Any]:
        """``health_percentage`` and which community files (README, CONTRIBUTING…) exist."""
        return self._r.json("GET", f"/repos/{self.full_name}/community/profile")
    
    # --- deployments and environments ------------------------------------------
    def deployments(self, **params: Any) -> Iterator[Deployment]:
        """``params``: ``sha``, ``ref``, ``task``, ``environment``."""
        from .deployments import Deployment

        for item in self._r.paginate(f"/repos/{self.full_name}/deployments", params=params):
            yield Deployment(self._r, item)

    def deployment(self, deployment_id: int) -> Deployment:
        from .deployments import Deployment

        return Deployment(self._r, self._r.json("GET", f"/repos/{self.full_name}/deployments/{deployment_id}"))

    def create_deployment(self, ref: str, environment: str = "production", **fields: Any) -> Deployment:
        """``fields``: ``task``, ``auto_merge``, ``required_contexts``, ``payload``, ``description``,
        ``transient_environment``, ``production_environment``."""
        from .deployments import Deployment

        payload = {"ref": ref, "environment": environment, **fields}
        return Deployment(self._r, self._r.json("POST", f"/repos/{self.full_name}/deployments", json=payload))

    def environments(self) -> Iterator[Environment]:
        from .deployments import Environment

        for item in self._r.paginate(f"/repos/{self.full_name}/environments", item_key="environments"):
            yield Environment(self._r, item)

    def environment(self, name: str) -> Environment:
        from .deployments import Environment

        return Environment(self._r, self._r.json("GET", f"/repos/{self.full_name}/environments/{name}"))

    def set_environment(self, name: str, **fields: Any) -> Environment:
        """Create or update. ``fields``: ``wait_timer``, ``reviewers``, ``prevent_self_review``,
        ``deployment_branch_policy``."""
        from .deployments import Environment

        data = self._r.json("PUT", f"/repos/{self.full_name}/environments/{name}", json=fields)
        return Environment(self._r, data)

    def delete_environment(self, name: str) -> None:
        self._r.request("DELETE", f"/repos/{self.full_name}/environments/{name}")
    
    # --- checks and statuses ----------------------------------------------------
    def check_runs(self, ref: str, **params: Any) -> Iterator[CheckRun]:
        """Check runs for a SHA, branch or tag. ``params``: ``check_name``, ``status``, ``filter`` (latest/all), ``app_id``."""
        from .checks import CheckRun

        url = f"/repos/{self.full_name}/commits/{ref}/check-runs"
        for item in self._r.paginate(url, params=params, item_key="check_runs"):
            yield CheckRun(self._r, item)

    def check_run(self, check_run_id: int) -> CheckRun:
        from .checks import CheckRun

        return CheckRun(self._r, self._r.json("GET", f"/repos/{self.full_name}/check-runs/{check_run_id}"))

    def create_check_run(self, name: str, head_sha: str, **fields: Any) -> CheckRun:
        """GitHub App only. ``fields``: ``status``, ``conclusion``, ``details_url``, ``external_id``, ``output``…"""
        from .checks import CheckRun

        payload = {"name": name, "head_sha": head_sha, **fields}
        return CheckRun(self._r, self._r.json("POST", f"/repos/{self.full_name}/check-runs", json=payload))

    def check_suites(self, ref: str, **params: Any) -> Iterator[CheckSuite]:
        """``params``: ``app_id``, ``check_name``."""
        from .checks import CheckSuite

        url = f"/repos/{self.full_name}/commits/{ref}/check-suites"
        for item in self._r.paginate(url, params=params, item_key="check_suites"):
            yield CheckSuite(self._r, item)

    def check_suite(self, check_suite_id: int) -> CheckSuite:
        from .checks import CheckSuite

        return CheckSuite(self._r, self._r.json("GET", f"/repos/{self.full_name}/check-suites/{check_suite_id}"))

    def statuses(self, ref: str) -> Iterator[dict[str, Any]]:
        """Every status posted for ``ref``, newest first."""
        yield from self._r.paginate(f"/repos/{self.full_name}/commits/{ref}/statuses")

    def combined_status(self, ref: str) -> CombinedStatus:
        """The latest status per context, rolled up into one ``state``."""
        from .checks import CombinedStatus

        return CombinedStatus(self._r, self._r.json("GET", f"/repos/{self.full_name}/commits/{ref}/status"))

    def create_status(
        self,
        sha: str,
        state: str,
        context: str = "default",
        description: str | None = None,
        target_url: str | None = None,
    ) -> dict[str, Any]:
        """``state``: error, failure, pending, success."""
        payload: dict[str, Any] = {"state": state, "context": context}
        if description is not None:
            payload["description"] = description
        if target_url is not None:
            payload["target_url"] = target_url
        return self._r.json("POST", f"/repos/{self.full_name}/statuses/{sha}", json=payload)
    
    # --- activity ---------------------------------------------------------------
    def stargazers(self) -> Iterator[User]:
        """Since July 2026 only admins and collaborators may list stargazers (others get 404/403
        or an empty list). Anyone can read :meth:`stargazer_count`."""
        for item in self._r.paginate(f"/repos/{self.full_name}/stargazers"):
            yield User(self._r, item)

    def stargazer_count(self) -> int:
        return self._r.json("GET", f"/repos/{self.full_name}/stargazers/count")["count"]

    def watchers(self) -> Iterator[User]:
        """Users watching the repository. Admins and collaborators only, since July 2026."""
        for item in self._r.paginate(f"/repos/{self.full_name}/subscribers"):
            yield User(self._r, item)

    def subscription(self) -> dict[str, Any] | None:
        """Your watch settings (``subscribed``, ``ignored``), or None if you aren't watching."""
        from .errors import NotFound

        try:
            return self._r.json("GET", f"/repos/{self.full_name}/subscription")
        except NotFound:
            return None

    def watch(self, ignored: bool = False) -> dict[str, Any]:
        """Watch all activity, or with ``ignored=True`` ignore the repository entirely."""
        payload = {"subscribed": not ignored, "ignored": ignored}
        return self._r.json("PUT", f"/repos/{self.full_name}/subscription", json=payload)

    def unwatch(self) -> None:
        self._r.request("DELETE", f"/repos/{self.full_name}/subscription")

    def events(self) -> Iterator[Event]:
        from .activity import Event

        for item in self._r.paginate(f"/repos/{self.full_name}/events"):
            yield Event(self._r, item)

    def notifications(self, all: bool = False, **params: Any) -> Iterator[Notification]:
        """Your notifications for this repository. ``params``: ``participating``, ``since``, ``before``."""
        from .activity import Notification

        params = {"all": str(all).lower(), **{k: str(v).lower() if isinstance(v, bool) else v for k, v in params.items()}}
        for item in self._r.paginate(f"/repos/{self.full_name}/notifications", params=params):
            yield Notification(self._r, item)
    # --- administration -----------------------------------------------------
    @property
    def _path(self) -> str:
        return f"/repos/{self.full_name}"

    def edit(self, **fields: Any) -> Repository:
        """``name`` (renames), ``description``, ``homepage``, ``private``/``visibility``, ``default_branch``,
        ``has_issues``, ``allow_squash_merge``, ``delete_branch_on_merge``, ``archived``…"""
        self.raw = self._r.json("PATCH", self._path, json=fields)
        return self

    def delete(self) -> None:
        """Permanently deletes the repository. Needs the ``delete_repo`` scope."""
        self._r.request("DELETE", self._path)

    def transfer(self, new_owner: str, new_name: str | None = None, team_ids: list[int] | None = None) -> Repository:
        payload: dict[str, Any] = {"new_owner": new_owner}
        if new_name:
            payload["new_name"] = new_name
        if team_ids:
            payload["team_ids"] = team_ids
        return Repository(self._r, self._r.json("POST", f"{self._path}/transfer", json=payload))

    def fork(self, organization: str | None = None, name: str | None = None, default_branch_only: bool = False) -> Repository:
        """Forking is asynchronous: the returned repo may take a moment to have contents."""
        payload: dict[str, Any] = {"default_branch_only": default_branch_only}
        if organization:
            payload["organization"] = organization
        if name:
            payload["name"] = name
        return Repository(self._r, self._r.json("POST", f"{self._path}/forks", json=payload))

    def forks(self, sort: str = "newest") -> Iterator[Repository]:
        """``sort``: newest, oldest, stargazers, watchers."""
        for item in self._r.paginate(f"{self._path}/forks", params={"sort": sort}):
            yield Repository(self._r, item)

    def create_from_template(self, name: str, owner: str | None = None, **fields: Any) -> Repository:
        """Generate a new repository from this template repository."""
        payload = {"name": name, **({"owner": owner} if owner else {}), **fields}
        return Repository(self._r, self._r.json("POST", f"{self._path}/generate", json=payload))

    def languages(self) -> dict[str, int]:
        """Bytes of code per language."""
        return self._r.json("GET", f"{self._path}/languages")

    def contributors(self, anon: bool = False) -> Iterator[User]:
        params = {"anon": "true"} if anon else None
        for item in self._r.paginate(f"{self._path}/contributors", params=params):
            yield User(self._r, item)

    # topics
    def topics(self) -> list[str]:
        return self._r.json("GET", f"{self._path}/topics")["names"]

    def set_topics(self, *names: str) -> list[str]:
        """Replace every topic (lowercase, letters, digits and hyphens)."""
        return self._r.json("PUT", f"{self._path}/topics", json={"names": list(names)})["names"]

    # collaborators
    def collaborators(self, affiliation: str = "all", permission: str | None = None) -> Iterator[User]:
        """``affiliation``: outside, direct, all. ``permission``: pull, triage, push, maintain, admin."""
        params = {"affiliation": affiliation, **({"permission": permission} if permission else {})}
        for item in self._r.paginate(f"{self._path}/collaborators", params=params):
            yield User(self._r, item)

    def has_collaborator(self, login: str) -> bool:
        from .errors import NotFound

        try:
            self._r.request("GET", f"{self._path}/collaborators/{login}")
        except NotFound:
            return False
        return True

    def collaborator_permission(self, login: str) -> str:
        """``admin``, ``write``, ``read`` or ``none`` (the ``role_name`` field has finer roles)."""
        return self._r.json("GET", f"{self._path}/collaborators/{login}/permission")["permission"]

    def add_collaborator(self, login: str, permission: str = "push") -> dict[str, Any] | None:
        """Returns the invitation, or None if the user already had access (permission updated)."""
        return self._r.json("PUT", f"{self._path}/collaborators/{login}", json={"permission": permission})

    def remove_collaborator(self, login: str) -> None:
        self._r.request("DELETE", f"{self._path}/collaborators/{login}")

    def invitations(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self._path}/invitations")

    # webhooks
    def hooks(self) -> Iterator[Hook]:
        from .repo_admin import Hook

        for item in self._r.paginate(f"{self._path}/hooks"):
            yield Hook(self._r, item)

    def hook(self, hook_id: int) -> Hook:
        from .repo_admin import Hook

        return Hook(self._r, self._r.json("GET", f"{self._path}/hooks/{hook_id}"))

    def create_hook(
        self,
        url: str,
        events: list[str] = ("push",),  # type: ignore[assignment]
        *,
        secret: str | None = None,
        content_type: str = "json",
        insecure_ssl: bool = False,
        active: bool = True,
    ) -> Hook:
        from .repo_admin import Hook

        config = {"url": url, "content_type": content_type, "insecure_ssl": "1" if insecure_ssl else "0"}
        if secret:
            config["secret"] = secret
        payload = {"name": "web", "config": config, "events": list(events), "active": active}
        return Hook(self._r, self._r.json("POST", f"{self._path}/hooks", json=payload))

    # deploy keys
    def deploy_keys(self) -> Iterator[DeployKey]:
        from .repo_admin import DeployKey

        for item in self._r.paginate(f"{self._path}/keys"):
            yield DeployKey(self._r, item)

    def add_deploy_key(self, title: str, key: str, read_only: bool = True) -> DeployKey:
        from .repo_admin import DeployKey

        payload = {"title": title, "key": key, "read_only": read_only}
        return DeployKey(self._r, self._r.json("POST", f"{self._path}/keys", json=payload))
    # --- issue comments and events ---------------------------------------------
    def issue_comments(self, **params: Any) -> Iterator[IssueComment]:
        """Comments on every issue and PR. ``params``: ``sort``, ``direction``, ``since``."""
        from .comments import IssueComment

        for item in self._r.paginate(f"/repos/{self.full_name}/issues/comments", params=params):
            yield IssueComment(self._r, item)

    def issue_comment(self, comment_id: int) -> IssueComment:
        from .comments import IssueComment

        return IssueComment(self._r, self._r.json("GET", f"/repos/{self.full_name}/issues/comments/{comment_id}"))

    def issue_events(self) -> Iterator[IssueEvent]:
        from .comments import IssueEvent

        for item in self._r.paginate(f"/repos/{self.full_name}/issues/events"):
            yield IssueEvent(self._r, item)
    # --- labels and milestones -------------------------------------------------
    def labels(self) -> Iterator[Label]:
        from .labels import Label

        for item in self._r.paginate(f"/repos/{self.full_name}/labels"):
            yield Label(self._r, item)

    def label(self, name: str) -> Label:
        from .labels import Label, label_path

        return Label(self._r, self._r.json("GET", f"/repos/{self.full_name}/labels/{label_path(name)}"))

    def create_label(self, name: str, color: str = "ededed", description: str | None = None) -> Label:
        """``color`` is a hex code without ``#``."""
        from .labels import Label

        payload = {"name": name, "color": color.lstrip("#"), **({"description": description} if description else {})}
        return Label(self._r, self._r.json("POST", f"/repos/{self.full_name}/labels", json=payload))

    def milestones(self, state: str = "open", **params: Any) -> Iterator[Milestone]:
        """``params``: ``sort`` (due_on/completeness), ``direction``."""
        from .labels import Milestone

        for item in self._r.paginate(f"/repos/{self.full_name}/milestones", params={"state": state, **params}):
            yield Milestone(self._r, item)

    def milestone(self, number: int) -> Milestone:
        from .labels import Milestone

        return Milestone(self._r, self._r.json("GET", f"/repos/{self.full_name}/milestones/{number}"))

    def create_milestone(self, title: str, **fields: Any) -> Milestone:
        """``fields``: ``state``, ``description``, ``due_on`` (ISO 8601)."""
        from .labels import Milestone

        return Milestone(
            self._r, self._r.json("POST", f"/repos/{self.full_name}/milestones", json={"title": title, **fields})
        )
    # --- releases -------------------------------------------------------------
    def releases(self) -> Iterator[Release]:
        """Newest first. Drafts are included only for users with push access."""
        from .releases import Release

        for item in self._r.paginate(f"/repos/{self.full_name}/releases"):
            yield Release(self._r, item)

    def release(self, release_id: int) -> Release:
        from .releases import Release

        return Release(self._r, self._r.json("GET", f"/repos/{self.full_name}/releases/{release_id}"))

    def latest_release(self) -> Release:
        """The latest published, non-prerelease, non-draft release (raises NotFound if none)."""
        from .releases import Release

        return Release(self._r, self._r.json("GET", f"/repos/{self.full_name}/releases/latest"))

    def release_by_tag(self, tag: str) -> Release:
        from .releases import Release

        return Release(self._r, self._r.json("GET", f"/repos/{self.full_name}/releases/tags/{tag}"))

    def create_release(
        self,
        tag_name: str,
        name: str | None = None,
        body: str | None = None,
        *,
        draft: bool = False,
        prerelease: bool = False,
        **fields: Any,
    ) -> Release:
        """``fields``: ``target_commitish``, ``generate_release_notes``, ``make_latest``, ``discussion_category_name``."""
        from .releases import Release

        payload: dict[str, Any] = {"tag_name": tag_name, "draft": draft, "prerelease": prerelease, **fields}
        if name is not None:
            payload["name"] = name
        if body is not None:
            payload["body"] = body
        return Release(self._r, self._r.json("POST", f"/repos/{self.full_name}/releases", json=payload))

    def generate_release_notes(self, tag_name: str, **fields: Any) -> dict[str, Any]:
        """``{"name", "body"}`` as GitHub would write them; ``fields``: ``previous_tag_name``, ``target_commitish``."""
        return self._r.json(
            "POST", f"/repos/{self.full_name}/releases/generate-notes", json={"tag_name": tag_name, **fields}
        )
    # --- commits, branches, tags ------------------------------------------------
    def commits(self, **params: Any) -> Iterator[Commit]:
        """``params``: ``sha`` (branch or SHA to start from), ``path``, ``author``, ``since``, ``until``."""
        from .refs import Commit

        for item in self._r.paginate(f"/repos/{self.full_name}/commits", params=params):
            yield Commit(self._r, item)

    def commit(self, ref: str) -> Commit:
        from .refs import Commit

        return Commit(self._r, self._r.json("GET", f"/repos/{self.full_name}/commits/{ref}"))

    def compare(self, base: str, head: str) -> Comparison:
        """``head`` may be ``"user:branch"`` to compare across forks."""
        from .refs import Comparison

        return Comparison(self._r, self._r.json("GET", f"/repos/{self.full_name}/compare/{base}...{head}"))

    def branches(self, protected: bool | None = None) -> Iterator[Branch]:
        from .refs import Branch

        params = {"protected": str(protected).lower()} if protected is not None else None
        for item in self._r.paginate(f"/repos/{self.full_name}/branches", params=params):
            yield Branch(self._r, item, self.full_name)

    def branch(self, name: str) -> Branch:
        from .refs import Branch

        return Branch(self._r, self._r.json("GET", f"/repos/{self.full_name}/branches/{name}"), self.full_name)

    def merge(self, base: str, head: str, commit_message: str | None = None) -> dict[str, Any] | None:
        """Merge ``head`` into branch ``base``. Returns the merge commit, or None if already merged."""
        payload = {"base": base, "head": head, **({"commit_message": commit_message} if commit_message else {})}
        return self._r.json("POST", f"/repos/{self.full_name}/merges", json=payload)

    def tags(self) -> Iterator[Tag]:
        from .refs import Tag

        for item in self._r.paginate(f"/repos/{self.full_name}/tags"):
            yield Tag(self._r, item)
    # --- contents -------------------------------------------------------------
    def contents(self, path: str = "", ref: str | None = None) -> Content | list[Content]:
        """A file (a :class:`Content`) or a directory (a list of them). ``ref``: branch, tag or SHA."""
        from .contents import Content

        params = {"ref": ref} if ref else None
        data = self._r.json("GET", f"/repos/{self.full_name}/contents/{path.strip('/')}", params=params)
        if isinstance(data, list):
            return [Content(self._r, item) for item in data]
        return Content(self._r, data)

    def file(self, path: str, ref: str | None = None) -> Content:
        """Like :meth:`contents` but insists on a file."""
        item = self.contents(path, ref)
        if isinstance(item, list) or not item.is_file:
            raise ValueError(f"{path!r} is not a file")
        return item

    def readme(self, ref: str | None = None, dir: str = "") -> Content:
        from .contents import Content

        path = f"/repos/{self.full_name}/readme" + (f"/{dir.strip('/')}" if dir else "")
        return Content(self._r, self._r.json("GET", path, params={"ref": ref} if ref else None))

    def put_file(
        self,
        path: str,
        message: str,
        content: bytes | str,
        *,
        sha: str | None = None,
        branch: str | None = None,
        committer: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Create a file, or update one (pass its current blob ``sha``). Returns ``{"content", "commit"}``."""
        from .contents import commit_payload, encode

        payload = commit_payload(message, branch, committer, content=encode(content), sha=sha)
        return self._r.json("PUT", f"/repos/{self.full_name}/contents/{path.strip('/')}", json=payload)

    def delete_file(
        self, path: str, message: str, sha: str, *, branch: str | None = None, committer: dict[str, str] | None = None
    ) -> dict[str, Any]:
        from .contents import commit_payload

        payload = commit_payload(message, branch, committer, sha=sha)
        return self._r.json("DELETE", f"/repos/{self.full_name}/contents/{path.strip('/')}", json=payload)

    def raw_file(self, path: str, ref: str | None = None) -> bytes:
        """File bytes via the raw media type; works for files up to 100 MB."""
        resp = self._r.request(
            "GET",
            f"/repos/{self.full_name}/contents/{path.strip('/')}",
            params={"ref": ref} if ref else None,
            headers={"Accept": "application/vnd.github.raw+json"},
        )
        return resp.content

    def archive(self, format: str = "tarball", ref: str = "") -> bytes:
        """The repository as a ``tarball`` or ``zipball`` (follows the redirect to codeload)."""
        if format not in ("tarball", "zipball"):
            raise ValueError("format must be 'tarball' or 'zipball'")
        path = f"/repos/{self.full_name}/{format}" + (f"/{ref}" if ref else "")
        return self._r.request("GET", path).content
    # --- pull requests ------------------------------------------------------
    def pulls(self, state: str = "open", **params: Any) -> Iterator[PullRequest]:
        """``params``: ``head`` (``"user:branch"``), ``base``, ``sort``, ``direction``."""
        from .pulls import PullRequest

        for item in self._r.paginate(f"/repos/{self.full_name}/pulls", params={"state": state, **params}):
            yield PullRequest(self._r, item)

    def pull(self, number: int) -> PullRequest:
        from .pulls import PullRequest

        return PullRequest(self._r, self._r.json("GET", f"/repos/{self.full_name}/pulls/{number}"))

    def create_pull(
        self, title: str, head: str, base: str, body: str | None = None, *, draft: bool = False, **fields: Any
    ) -> PullRequest:
        """``head`` is a branch name, or ``"owner:branch"`` for a fork."""
        from .pulls import PullRequest

        payload = {"title": title, "head": head, "base": base, "draft": draft, **fields}
        if body is not None:
            payload["body"] = body
        return PullRequest(self._r, self._r.json("POST", f"/repos/{self.full_name}/pulls", json=payload))

    def review_comments(self, **params: Any) -> Iterator[ReviewComment]:
        """Diff comments on every pull request in the repository."""
        from .pulls import ReviewComment

        for item in self._r.paginate(f"/repos/{self.full_name}/pulls/comments", params=params):
            yield ReviewComment(self._r, item)


class Issue(Resource):
    number: int
    title: str
    state: str

    def __repr__(self) -> str:
        return f"Issue(#{self.number} {self.title!r})"

    @property
    def is_pull_request(self) -> bool:
        return "pull_request" in self.raw

    def as_pull_request(self) -> PullRequest:
        """Fetch the pull request behind an issue whose :attr:`is_pull_request` is true."""
        from .pulls import PullRequest

        return PullRequest(self._r, self._r.json("GET", self.raw["pull_request"]["url"]))

    @property
    def user(self) -> User:
        return User(self._r, self.raw["user"])

    @property
    def reactions(self) -> Reactions:
        """``issue.reactions.add("+1")``, ``list(issue.reactions)``, ``.counts()``, ``.delete(id)``."""
        from .reactions import Reactions

        return Reactions(self._r, self.raw["url"])

    def comment(self, body: str) -> dict[str, Any]:
        return self._r.json("POST", f"{self.raw['url']}/comments", json={"body": body})
    
    def comment(self, body: str) -> IssueComment:
        from .comments import IssueComment

        return IssueComment(self._r, self._r.json("POST", f"{self.raw['url']}/comments", json={"body": body}))

    def comments(self, since: str | None = None) -> Iterator[IssueComment]:
        """Oldest first. ``since`` is an ISO 8601 timestamp."""
        from .comments import IssueComment

        params = {"since": since} if since else None
        for item in self._r.paginate(f"{self.raw['url']}/comments", params=params):
            yield IssueComment(self._r, item)

    def events(self) -> Iterator[IssueEvent]:
        from .comments import IssueEvent

        for item in self._r.paginate(f"{self.raw['url']}/events"):
            yield IssueEvent(self._r, item)

    def timeline(self) -> Iterator[Resource]:
        """Everything that happened, in order: comments as :class:`IssueComment`, the rest as :class:`IssueEvent`."""
        from .comments import timeline_item

        for item in self._r.paginate(f"{self.raw['url']}/timeline"):
            yield timeline_item(self._r, item)

    def lock(self, reason: str | None = None) -> None:
        """``reason``: ``off-topic``, ``too heated``, ``resolved`` or ``spam``."""
        self._r.request("PUT", f"{self.raw['url']}/lock", json={"lock_reason": reason} if reason else None)

    def unlock(self) -> None:
        self._r.request("DELETE", f"{self.raw['url']}/lock")

    def edit(self, **fields: Any) -> Issue:
        self.raw = self._r.json("PATCH", self.raw["url"], json=fields)
        return self

    # --- labels -----------------------------------------------------------------
    def labels(self) -> list[Label]:
        """The issue's labels as fetched (no request)."""
        from .labels import Label

        return [Label(self._r, item) for item in self.raw.get("labels", [])]

    def add_labels(self, *names: str) -> list[Label]:
        from .labels import Label

        data = self._r.json("POST", f"{self.raw['url']}/labels", json={"labels": list(names)})
        self.raw["labels"] = data
        return [Label(self._r, item) for item in data]

    def set_labels(self, *names: str) -> list[Label]:
        """Replace all labels (no names clears them)."""
        from .labels import Label

        data = self._r.json("PUT", f"{self.raw['url']}/labels", json={"labels": list(names)})
        self.raw["labels"] = data
        return [Label(self._r, item) for item in data]

    def remove_label(self, name: str) -> list[Label]:
        from .labels import Label, label_path

        data = self._r.json("DELETE", f"{self.raw['url']}/labels/{label_path(name)}")
        self.raw["labels"] = data
        return [Label(self._r, item) for item in data]

    @property
    def milestone(self) -> Milestone | None:
        from .labels import Milestone

        return Milestone(self._r, self.raw["milestone"]) if self.raw.get("milestone") else None
