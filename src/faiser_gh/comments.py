"""Issue comments, issue events and timelines.

https://docs.github.com/en/rest/issues/comments, https://docs.github.com/en/rest/issues/events,
https://docs.github.com/en/rest/issues/timeline
"""

from __future__ import annotations

from typing import Any

from .models import Resource, User


class IssueComment(Resource):
    id: int
    body: str

    def __repr__(self) -> str:
        return f"IssueComment({self.raw.get('id')!r})"

    @property
    def user(self) -> User:
        return User(self._r, self.raw["user"])

    @property
    def issue_number(self) -> int:
        return int(self.raw["issue_url"].rsplit("/", 1)[1])

    def edit(self, body: str) -> IssueComment:
        self.raw = self._r.json("PATCH", self.raw["url"], json={"body": body})
        return self

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])


class IssueEvent(Resource):
    """``event`` is e.g. ``closed``, ``labeled``, ``assigned``, ``referenced``, ``renamed``."""

    event: str

    def __repr__(self) -> str:
        return f"IssueEvent({self.raw.get('event')!r})"

    @property
    def actor(self) -> User | None:
        return User(self._r, self.raw["actor"]) if self.raw.get("actor") else None


def timeline_item(requester: Any, data: dict[str, Any]) -> Resource:
    if data.get("event") == "commented":
        return IssueComment(requester, data)
    return IssueEvent(requester, data)
