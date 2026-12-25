"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .activity import Event, Notification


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
