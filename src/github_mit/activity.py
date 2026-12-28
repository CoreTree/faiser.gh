"""Activity: stars, watching, notifications, events.

https://docs.github.com/en/rest/activity
"""

from __future__ import annotations

from typing import Any

from .models import Repository, Resource, User


class Event(Resource):
    """``type`` is e.g. ``PushEvent``, ``IssuesEvent``, ``WatchEvent``; details are in ``payload``."""

    type: str

    def __repr__(self) -> str:
        return f"Event({self.raw.get('type')!r} by {self.raw.get('actor', {}).get('login')!r})"

    @property
    def actor(self) -> User:
        return User(self._r, self.raw["actor"])

    @property
    def repo_name(self) -> str:
        return self.raw["repo"]["name"]


class Notification(Resource):
    """A notification thread: ``reason``, ``unread``, ``subject`` (``title``, ``type``, ``url``)…"""

    id: str
    unread: bool

    def __repr__(self) -> str:
        subject = self.raw.get("subject", {})
        return f"Notification({subject.get('type')!r} {subject.get('title')!r})"

    @property
    def repository(self) -> Repository:
        return Repository(self._r, self.raw["repository"])

    @property
    def title(self) -> str:
        return self.raw["subject"]["title"]

    def mark_read(self) -> None:
        self._r.request("PATCH", self.raw["url"])
        self.raw["unread"] = False

    def mark_done(self) -> None:
        """Removes it from the inbox."""
        self._r.request("DELETE", self.raw["url"])

    def mute(self) -> None:
        """Stop notifications for this thread until you comment or are @mentioned."""
        self._r.request("PUT", f"{self.raw['url']}/subscription", json={"ignored": True})

    def unsubscribe(self) -> None:
        self._r.request("DELETE", f"{self.raw['url']}/subscription")

    def subject(self) -> Any:
        """Fetch the issue, PR, release… the notification is about, as JSON."""
        url = self.raw["subject"].get("url")
        return self._r.json("GET", url) if url else None
