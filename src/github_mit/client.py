from __future__ import annotations

from typing import Any, Iterator

import requests

from ._http import DEFAULT_API_VERSION, DEFAULT_BASE_URL, RateLimit, Requester
from .auth import Auth
from .gists import Gist, files_payload
from .models import Repository, User
from .reactions import Reactions, reactions_for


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
