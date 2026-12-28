"""Gists: https://docs.github.com/en/rest/gists"""

from __future__ import annotations

from typing import Any, Iterator

from .errors import NotFound
from .models import Resource, User


def files_payload(files: dict[str, str | None]) -> dict[str, Any]:
    """``{"name": "content"}``; a ``None`` value deletes that file on edit."""
    return {name: (None if content is None else {"content": content}) for name, content in files.items()}


class Gist(Resource):
    id: str
    description: str | None

    def __repr__(self) -> str:
        return f"Gist({self.raw.get('id')!r} {list(self.raw.get('files', {}))})"

    @property
    def owner(self) -> User | None:
        return User(self._r, self.raw["owner"]) if self.raw.get("owner") else None

    @property
    def contents(self) -> dict[str, str]:
        """File name → text. Listings omit content; ``gh.gist(id)`` has it (truncated past 1 MB)."""
        return {name: f.get("content", "") for name, f in self.raw.get("files", {}).items()}

    def edit(self, description: str | None = None, files: dict[str, str | None] | None = None) -> Gist:
        payload: dict[str, Any] = {}
        if description is not None:
            payload["description"] = description
        if files:
            payload["files"] = files_payload(files)
        self.raw = self._r.json("PATCH", self.raw["url"], json=payload)
        return self

    def rename_file(self, old: str, new: str) -> Gist:
        self.raw = self._r.json("PATCH", self.raw["url"], json={"files": {old: {"filename": new}}})
        return self

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])

    def fork(self) -> Gist:
        return Gist(self._r, self._r.json("POST", f"{self.raw['url']}/forks"))

    def forks(self) -> Iterator[Gist]:
        for item in self._r.paginate(f"{self.raw['url']}/forks"):
            yield Gist(self._r, item)

    def history(self) -> Iterator[dict[str, Any]]:
        """Revisions: ``version``, ``committed_at``, ``change_status``."""
        yield from self._r.paginate(f"{self.raw['url']}/commits")

    def revision(self, sha: str) -> Gist:
        return Gist(self._r, self._r.json("GET", f"{self.raw['url']}/{sha}"))

    def star(self) -> None:
        self._r.request("PUT", f"{self.raw['url']}/star")

    def unstar(self) -> None:
        self._r.request("DELETE", f"{self.raw['url']}/star")

    def is_starred(self) -> bool:
        try:
            self._r.request("GET", f"{self.raw['url']}/star")
        except NotFound:
            return False
        return True

    def comments(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self.raw['url']}/comments")

    def comment(self, body: str) -> dict[str, Any]:
        return self._r.json("POST", f"{self.raw['url']}/comments", json={"body": body})
