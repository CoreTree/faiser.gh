from __future__ import annotations

from typing import Any, Iterator

import requests

from ._http import DEFAULT_API_VERSION, DEFAULT_BASE_URL, RateLimit, Requester
from .auth import Auth
from .apps import Installation, create_installation_token
from .models import Repository, User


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

    def search_repos(self, query: str, **params: Any) -> Iterator[Repository]:
        for item in self._r.paginate("/search/repositories", params={"q": query, **params}, item_key="items"):
            yield Repository(self._r, item)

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
