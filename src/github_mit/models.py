"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .repo_admin import DeployKey, Hook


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


class Repository(Resource):
    full_name: str
    name: str
    id: int

    def __repr__(self) -> str:
        return f"Repository({self.full_name!r})"

    @property
    def owner(self) -> User:
        return User(self._r, self.raw["owner"])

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


class Issue(Resource):
    number: int
    title: str
    state: str

    def __repr__(self) -> str:
        return f"Issue(#{self.number} {self.title!r})"

    @property
    def is_pull_request(self) -> bool:
        return "pull_request" in self.raw

    @property
    def user(self) -> User:
        return User(self._r, self.raw["user"])

    def comment(self, body: str) -> dict[str, Any]:
        return self._r.json("POST", f"{self.raw['url']}/comments", json={"body": body})

    def edit(self, **fields: Any) -> Issue:
        self.raw = self._r.json("PATCH", self.raw["url"], json=fields)
        return self
