"""Reactions: https://docs.github.com/en/rest/reactions

Works on anything with an API ``url`` that supports reactions: issues, pull requests,
issue comments, review comments, commit comments and releases.
"""

from __future__ import annotations

from typing import Any, Iterator

CONTENT = ("+1", "-1", "laugh", "confused", "heart", "hooray", "rocket", "eyes")


class Reactions:
    def __init__(self, requester: Any, subject_url: str):
        self._r = requester
        self._url = f"{subject_url.rstrip('/')}/reactions"

    def __repr__(self) -> str:
        return f"Reactions({self._url!r})"

    def __iter__(self) -> Iterator[dict[str, Any]]:
        return self.list()

    def list(self, content: str | None = None) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(self._url, params={"content": content} if content else None)

    def add(self, content: str) -> dict[str, Any]:
        """``content``: +1, -1, laugh, confused, heart, hooray, rocket, eyes. Idempotent per user."""
        if content not in CONTENT:
            raise ValueError(f"reaction must be one of {', '.join(CONTENT)}")
        return self._r.json("POST", self._url, json={"content": content})

    def delete(self, reaction_id: int) -> None:
        self._r.request("DELETE", f"{self._url}/{reaction_id}")

    def counts(self) -> dict[str, int]:
        """Totals per reaction (lists every reaction; fetched issues and comments also carry `raw["reactions"]`)."""
        out: dict[str, int] = {c: 0 for c in CONTENT}
        for r in self.list():
            out[r["content"]] = out.get(r["content"], 0) + 1
        return out


def reactions_for(requester: Any, subject: Any) -> Reactions:
    url = subject if isinstance(subject, str) else subject.raw["url"]
    return Reactions(requester, url)
