"""Search: https://docs.github.com/en/rest/search/search

Every search returns at most 1,000 results and has its own rate limit (30 requests a
minute authenticated, 10 for code search). Results stream lazily, page by page.
"""

from __future__ import annotations

from typing import Any, Iterator

from .models import Repository, Resource, User


class CodeResult(Resource):
    """A file matching a code search: ``name``, ``path``, ``sha``, ``html_url``…"""

    path: str

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CodeResult) and (self.raw.get("url"), self.raw.get("sha")) == (
            other.raw.get("url"), other.raw.get("sha"))

    def __hash__(self) -> int:
        return hash((CodeResult, self.raw.get("url")))

    def __repr__(self) -> str:
        return f"CodeResult({self.repository.full_name}:{self.raw.get('path')})"

    @property
    def repository(self) -> Repository:
        return Repository(self._r, self.raw["repository"])

    @property
    def fragments(self) -> list[str]:
        """Matched snippets; present only when searched with ``text_match=True``."""
        return [m["fragment"] for m in self.raw.get("text_matches", [])]


class CommitResult(Resource):
    """A commit matching a commit search."""

    sha: str

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CommitResult) and self.raw.get("sha") == other.raw.get("sha")

    def __hash__(self) -> int:
        return hash((CommitResult, self.raw.get("sha")))

    def __repr__(self) -> str:
        return f"CommitResult({self.raw.get('sha', '')[:7]} {self.message.splitlines()[0] if self.message else ''!r})"

    @property
    def message(self) -> str:
        return self.raw["commit"]["message"]

    @property
    def repository(self) -> Repository:
        return Repository(self._r, self.raw["repository"])


def search(
    requester: Any, kind: str, query: str, *, text_match: bool = False, **params: Any
) -> Iterator[dict[str, Any]]:
    headers = {"Accept": "application/vnd.github.text-match+json"} if text_match else None
    params = {"per_page": 100, "q": query, **params}
    url: str | None = f"/search/{kind}"
    while url:
        resp = requester.request("GET", url, params=params, headers=headers)
        yield from resp.json()["items"]
        url = resp.links.get("next", {}).get("url")
        params = None


def search_count(requester: Any, kind: str, query: str) -> int:
    """``total_count`` for a query, with a single one-result request."""
    return requester.json("GET", f"/search/{kind}", params={"q": query, "per_page": 1})["total_count"]


__all__ = ["CodeResult", "CommitResult", "User", "search", "search_count"]
