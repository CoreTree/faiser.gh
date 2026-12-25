from __future__ import annotations

from typing import Any, Iterator

import requests

from ._http import DEFAULT_API_VERSION, DEFAULT_BASE_URL, RateLimit, Requester
from .auth import Auth
from .models import Repository, User
from .packages import Package, check_type, packages_path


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
