from __future__ import annotations

from typing import Any, Iterator

import requests

from ._http import DEFAULT_API_VERSION, DEFAULT_BASE_URL, RateLimit, Requester
from .auth import Auth
from .apps import Installation, create_installation_token
from .gists import Gist, files_payload
from .models import Repository, User
from .packages import Package, check_type, packages_path
from .reactions import Reactions, reactions_for
from .activity import Event, Notification
from .errors import NotFound
from .models import Issue, Repository, User
from .search import CodeResult, CommitResult, search, search_count
from .models import Repository, User
from .orgs import Organization


class GitHub:
    """Entry point.

    >>> gh = GitHub(Token.from_env())
    >>> gh.repo("python/cpython").stargazers_count

    For GitHub Enterprise Server pass ``base_url="https://HOST/api/v3"``.
    Anything not wrapped yet is reachable through :meth:`request` and :meth:`paginate`.
    """

    def __init__(
        self,
        auth: Auth | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        api_version: str | None = DEFAULT_API_VERSION,
        timeout: float = 30.0,
        session: requests.Session | None = None,
    ):
        self._r = Requester(auth, base_url, api_version, timeout, session)

    # --- resources -------------------------------------------------------
    def me(self) -> User:
        """The authenticated user."""
        return User(self._r, self._r.json("GET", "/user"))

    def user(self, login: str) -> User:
        return User(self._r, self._r.json("GET", f"/users/{login}"))

    def repo(self, full_name: str) -> Repository:
        """``full_name`` is ``"owner/name"``."""
        return Repository(self._r, self._r.json("GET", f"/repos/{full_name}"))

    # --- GitHub Apps (authenticate with App(...)) ---------------------------
    def app(self, slug: str | None = None) -> dict[str, Any]:
        """The authenticated app (needs ``App`` auth), or any public app by ``slug``."""
        return self._r.json("GET", f"/apps/{slug}" if slug else "/app")

    def app_installations(self) -> Iterator[Installation]:
        for item in self._r.paginate("/app/installations"):
            yield Installation(self._r, item)

    def app_installation(self, installation_id: int) -> Installation:
        return Installation(self._r, self._r.json("GET", f"/app/installations/{installation_id}"))

    def repo_installation(self, full_name: str) -> Installation:
        """The app's installation that covers ``owner/repo`` (NotFound if none)."""
        return Installation(self._r, self._r.json("GET", f"/repos/{full_name}/installation"))

    def org_installation(self, org: str) -> Installation:
        return Installation(self._r, self._r.json("GET", f"/orgs/{org}/installation"))

    def user_installation(self, login: str) -> Installation:
        return Installation(self._r, self._r.json("GET", f"/users/{login}/installation"))

    def create_installation_token(
        self,
        installation_id: int,
        repositories: list[str] | None = None,
        permissions: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return create_installation_token(self._r, installation_id, repositories, permissions)

    def installation_repos(self) -> Iterator[Repository]:
        """Repositories an installation token can access (needs ``AppInstallation`` auth)."""
        for item in self._r.paginate("/installation/repositories", item_key="repositories"):
            yield Repository(self._r, item)

    # --- meta and utilities -------------------------------------------------
    def rate_limit_status(self) -> dict[str, Any]:
        """Every rate-limit bucket (``core``, ``search``, ``graphql``, ``code_search``…) with
        ``limit``, ``remaining``, ``reset``. This request does not count against the limit."""
        return self._r.json("GET", "/rate_limit")["resources"]

    def meta(self) -> dict[str, Any]:
        """GitHub's IP ranges (``hooks``, ``actions``, ``git``…) and SSH host key fingerprints."""
        return self._r.json("GET", "/meta")

    def api_versions(self) -> list[str]:
        """REST API versions this server supports, e.g. ``["2022-11-28", "2026-03-10"]``."""
        return self._r.json("GET", "/versions")

    def zen(self) -> str:
        return self._r.request("GET", "/zen").text

    def render_markdown(self, text: str, mode: str = "markdown", context: str | None = None) -> str:
        """Render to HTML. ``mode="gfm"`` with ``context="owner/repo"`` links issues and mentions."""
        payload: dict[str, Any] = {"text": text, "mode": mode}
        if context:
            payload["context"] = context
        return self._r.request("POST", "/markdown", json=payload).text

    def licenses(self, featured: bool | None = None) -> list[dict[str, Any]]:
        """Commonly used licenses: ``key``, ``name``, ``spdx_id``."""
        params = {"featured": str(featured).lower()} if featured is not None else None
        return list(self._r.paginate("/licenses", params=params))

    def license(self, key: str) -> dict[str, Any]:
        """Full license text in ``body``, plus ``permissions``, ``conditions``, ``limitations``."""
        return self._r.json("GET", f"/licenses/{key}")

    def gitignore_templates(self) -> list[str]:
        return self._r.json("GET", "/gitignore/templates")

    def gitignore_template(self, name: str) -> str:
        """The template's text, e.g. ``gitignore_template("Python")``."""
        return self._r.json("GET", f"/gitignore/templates/{name}")["source"]

    def emojis(self) -> dict[str, str]:
        """Emoji name → image URL."""
        return self._r.json("GET", "/emojis")
    
    # --- packages ----------------------------------------------------------
    def packages(
        self, package_type: str, *, user: str | None = None, org: str | None = None, **params: Any
    ) -> Iterator[Package]:
        """Packages of one type (npm, maven, rubygems, docker, nuget, container) for you, ``user`` or ``org``.
        Needs a classic token with ``read:packages``. ``params``: ``visibility``."""
        path = packages_path(user, org)
        for item in self._r.paginate(path, params={"package_type": check_type(package_type), **params}):
            yield Package(self._r, item)

    def package(self, package_type: str, name: str, *, user: str | None = None, org: str | None = None) -> Package:
        path = f"{packages_path(user, org)}/{check_type(package_type)}/{name}"
        return Package(self._r, self._r.json("GET", path))

    # --- global advisories -------------------------------------------------
    def advisories(self, **params: Any) -> Iterator[dict[str, Any]]:
        """The GitHub Advisory Database. ``params``: ``ghsa_id``, ``cve_id``, ``ecosystem``, ``severity``,
        ``affects`` (e.g. ``"requests@2.30.0"``), ``type`` (reviewed/malware/unreviewed)."""
        yield from self._r.paginate("/advisories", params=params)

    def advisory(self, ghsa_id: str) -> dict[str, Any]:
        return self._r.json("GET", f"/advisories/{ghsa_id}")
    
    # --- gists -------------------------------------------------------------
    def gist(self, gist_id: str) -> Gist:
        return Gist(self._r, self._r.json("GET", f"/gists/{gist_id}"))

    def gists(self, since: str | None = None) -> Iterator[Gist]:
        """Your gists (anonymous: public gists)."""
        for item in self._r.paginate("/gists", params={"since": since} if since else None):
            yield Gist(self._r, item)

    def public_gists(self) -> Iterator[Gist]:
        for item in self._r.paginate("/gists/public"):
            yield Gist(self._r, item)

    def starred_gists(self) -> Iterator[Gist]:
        for item in self._r.paginate("/gists/starred"):
            yield Gist(self._r, item)

    def create_gist(self, files: dict[str, str], description: str | None = None, public: bool = False) -> Gist:
        payload: dict[str, Any] = {"files": files_payload(files), "public": public}  # type: ignore[arg-type]
        if description is not None:
            payload["description"] = description
        return Gist(self._r, self._r.json("POST", "/gists", json=payload))

    # --- reactions ---------------------------------------------------------
    def reactions(self, subject: Any) -> Reactions:
        """Reactions on anything with an API ``url`` (a model or the URL itself)."""
        return reactions_for(self._r, subject)
    # --- activity ----------------------------------------------------------
    def starred(self, **params: Any) -> Iterator[Repository]:
        """Repositories the authenticated user has starred."""
        for item in self._r.paginate("/user/starred", params=params):
            yield Repository(self._r, item)

    def has_starred(self, full_name: str) -> bool:
        try:
            self._r.request("GET", f"/user/starred/{full_name}")
        except NotFound:
            return False
        return True

    def star(self, full_name: str) -> None:
        self._r.request("PUT", f"/user/starred/{full_name}")

    def unstar(self, full_name: str) -> None:
        self._r.request("DELETE", f"/user/starred/{full_name}")

    def watched(self) -> Iterator[Repository]:
        """Repositories the authenticated user watches."""
        for item in self._r.paginate("/user/subscriptions"):
            yield Repository(self._r, item)

    def notifications(self, all: bool = False, **params: Any) -> Iterator[Notification]:
        """Unread notifications (``all=True`` includes read ones). ``params``: ``participating``,
        ``since``, ``before``. Needs a classic token with ``notifications`` scope, or ``gh``'s token."""
        params = {"all": str(all).lower(), **{k: str(v).lower() if isinstance(v, bool) else v for k, v in params.items()}}
        for item in self._r.paginate("/notifications", params=params):
            yield Notification(self._r, item)

    def notification(self, thread_id: str | int) -> Notification:
        return Notification(self._r, self._r.json("GET", f"/notifications/threads/{thread_id}"))

    def mark_notifications_read(self, last_read_at: str | None = None) -> None:
        """Mark everything up to ``last_read_at`` (ISO 8601; default now) as read."""
        self._r.request("PUT", "/notifications", json={"last_read_at": last_read_at} if last_read_at else {})

    def public_events(self) -> Iterator[Event]:
        """Recent public events across GitHub (delayed by about five minutes)."""
        for item in self._r.paginate("/events"):
            yield Event(self._r, item)
    
    def create_repo(self, name: str, **fields: Any) -> Repository:
        """A repository for the authenticated user. ``fields``: ``private``, ``description``,
        ``auto_init``, ``gitignore_template``, ``license_template``, ``has_issues``…
        For an organization use ``POST /orgs/{org}/repos``."""
        return Repository(self._r, self._r.json("POST", "/user/repos", json={"name": name, **fields}))
    
    # --- search ----------------------------------------------------------
    # ``params`` are ``sort`` and ``order``; ``text_match=True`` adds matched snippets.
    def org(self, login: str) -> Organization:
        return Organization(self._r, self._r.json("GET", f"/orgs/{login}"))

    def orgs(self) -> Iterator[Organization]:
        """Organizations the authenticated user belongs to (``read:org`` scope for private memberships)."""
        for item in self._r.paginate("/user/orgs"):
            yield Organization(self._r, item)

    def my_teams(self) -> Iterator[Any]:
        """Teams the authenticated user belongs to, across organizations."""
        from .orgs import Team

        for item in self._r.paginate("/user/teams"):
            yield Team(self._r, item)

    def search_repos(self, query: str, **params: Any) -> Iterator[Repository]:
        for item in self._r.paginate("/search/repositories", params={"q": query, **params}, item_key="items"):
            yield Repository(self._r, item)

    def search_code(self, query: str, *, text_match: bool = False, **params: Any) -> Iterator[CodeResult]:
        """Needs authentication. Query must include a term, e.g. ``"Requester repo:octo/x"``."""
        for item in search(self._r, "code", query, text_match=text_match, **params):
            yield CodeResult(self._r, item)

    def search_issues(self, query: str, *, text_match: bool = False, **params: Any) -> Iterator[Issue]:
        """Issues and pull requests. Include ``is:issue`` or ``is:pr`` in the query."""
        for item in search(self._r, "issues", query, text_match=text_match, **params):
            yield Issue(self._r, item)

    def search_users(self, query: str, *, text_match: bool = False, **params: Any) -> Iterator[User]:
        """Users and organizations (``type:org``)."""
        for item in search(self._r, "users", query, text_match=text_match, **params):
            yield User(self._r, item)

    def search_commits(self, query: str, *, text_match: bool = False, **params: Any) -> Iterator[CommitResult]:
        for item in search(self._r, "commits", query, text_match=text_match, **params):
            yield CommitResult(self._r, item)

    def search_topics(self, query: str, **params: Any) -> Iterator[dict[str, Any]]:
        yield from search(self._r, "topics", query, **params)

    def search_count(self, kind: str, query: str) -> int:
        """How many results a query has. ``kind``: repositories, code, issues, users, commits, topics."""
        return search_count(self._r, kind, query)

    # --- escape hatches --------------------------------------------------
    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        """Call any endpoint and get decoded JSON back (or None for empty bodies)."""
        return self._r.json(method, path, **kwargs)

    def request_raw(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        """Like :meth:`request` but returns the ``requests.Response`` (for non-JSON bodies, headers)."""
        return self._r.request(method, path, **kwargs)

    def paginate(self, path: str, **kwargs: Any) -> Iterator[Any]:
        return self._r.paginate(path, **kwargs)

    @property
    def requester(self) -> Requester:
        """The transport, for constructing models yourself: ``Repository(gh.requester, data)``."""
        return self._r

    @property
    def rate_limit(self) -> RateLimit:
        """Rate-limit state from the most recent response."""
        return self._r.rate_limit

    def close(self) -> None:
        self._r.session.close()

    def __enter__(self) -> GitHub:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
