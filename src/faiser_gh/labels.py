"""Labels and milestones.

https://docs.github.com/en/rest/issues/labels, https://docs.github.com/en/rest/issues/milestones
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from .models import Resource


class Label(Resource):
    name: str
    color: str

    def __repr__(self) -> str:
        return f"Label({self.raw.get('name')!r})"

    def edit(self, *, new_name: str | None = None, color: str | None = None, description: str | None = None) -> Label:
        """``color`` is a hex code without ``#``."""
        payload = {k: v for k, v in (("new_name", new_name), ("color", color), ("description", description)) if v is not None}
        self.raw = self._r.json("PATCH", self.raw["url"], json=payload)
        return self

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])


class Milestone(Resource):
    number: int
    title: str
    state: str

    def __repr__(self) -> str:
        return f"Milestone(#{self.raw.get('number')} {self.raw.get('title')!r})"

    def edit(self, **fields: Any) -> Milestone:
        """``title``, ``state`` (open/closed), ``description``, ``due_on`` (ISO 8601)."""
        self.raw = self._r.json("PATCH", self.raw["url"], json=fields)
        return self

    def close(self) -> Milestone:
        return self.edit(state="closed")

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])

    def labels(self) -> list[Label]:
        """Labels of every issue in the milestone."""
        return [Label(self._r, item) for item in self._r.paginate(f"{self.raw['url']}/labels")]


def label_path(name: str) -> str:
    return quote(name, safe="")
