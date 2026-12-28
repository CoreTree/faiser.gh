"""Checks and commit statuses.

https://docs.github.com/en/rest/checks, https://docs.github.com/en/rest/commits/statuses

Creating and updating check runs needs GitHub App authentication; statuses work with any
token that has write access.
"""

from __future__ import annotations

from typing import Any, Iterator

from .models import Resource


class CheckRun(Resource):
    id: int
    name: str
    status: str
    conclusion: str | None

    def __repr__(self) -> str:
        return f"CheckRun({self.raw.get('name')!r} {self.raw.get('status')}/{self.raw.get('conclusion')})"

    def update(self, **fields: Any) -> CheckRun:
        """``status``, ``conclusion``, ``completed_at``, ``output`` ({title, summary, text, annotations}),
        ``details_url``, ``actions``… (GitHub App only)."""
        self.raw = self._r.json("PATCH", self.raw["url"], json=fields)
        return self

    def complete(self, conclusion: str, title: str | None = None, summary: str | None = None, **fields: Any) -> CheckRun:
        """``conclusion``: success, failure, neutral, cancelled, skipped, timed_out, action_required."""
        if title is not None or summary is not None:
            fields["output"] = {"title": title or self.raw.get("name"), "summary": summary or ""}
        return self.update(status="completed", conclusion=conclusion, **fields)

    def annotations(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self.raw['url']}/annotations")

    def rerequest(self) -> None:
        self._r.request("POST", f"{self.raw['url']}/rerequest")


class CheckSuite(Resource):
    id: int
    status: str
    conclusion: str | None

    def __repr__(self) -> str:
        app = (self.raw.get("app") or {}).get("slug")
        return f"CheckSuite({self.raw.get('id')} {app!r} {self.raw.get('status')}/{self.raw.get('conclusion')})"

    def check_runs(self, **params: Any) -> Iterator[CheckRun]:
        for item in self._r.paginate(self.raw["check_runs_url"], params=params, item_key="check_runs"):
            yield CheckRun(self._r, item)

    def rerequest(self) -> None:
        self._r.request("POST", f"{self.raw['url']}/rerequest")


class CombinedStatus(Resource):
    """``state`` (failure, pending, success), ``statuses`` (latest per context), ``total_count``."""

    state: str

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CombinedStatus) and self.raw == other.raw

    def __hash__(self) -> int:
        return hash((CombinedStatus, self.raw.get("sha")))

    def __repr__(self) -> str:
        return f"CombinedStatus({self.raw.get('state')!r}, {self.raw.get('total_count')} contexts)"

    @property
    def by_context(self) -> dict[str, str]:
        return {s["context"]: s["state"] for s in self.raw.get("statuses", [])}
