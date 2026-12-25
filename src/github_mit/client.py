from __future__ import annotations

from typing import Any, Iterator

import requests

from ._http import DEFAULT_API_VERSION, DEFAULT_BASE_URL, RateLimit, Requester
from .auth import Auth
from .activity import Event, Notification
from .errors import NotFound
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
