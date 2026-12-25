"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .comments import IssueComment, IssueEvent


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
