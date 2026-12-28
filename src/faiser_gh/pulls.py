"""Pull requests: https://docs.github.com/en/rest/pulls"""

from __future__ import annotations

from typing import Any, Iterable, Iterator

from .errors import NotFound
from .models import Resource, User


class PullRequest(Resource):
    number: int
    title: str
    state: str

    def __repr__(self) -> str:
        return f"PullRequest(#{self.number} {self.title!r})"

    @property
    def _path(self) -> str:
        return self.raw["url"]

    @property
    def user(self) -> User:
        return User(self._r, self.raw["user"])

    def edit(self, **fields: Any) -> PullRequest:
        """``title``, ``body``, ``state`` (open/closed), ``base``, ``maintainer_can_modify``."""
        self.raw = self._r.json("PATCH", self._path, json=fields)
        return self

    def close(self) -> PullRequest:
        return self.edit(state="closed")

    def commits(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self._path}/commits")

    def files(self) -> Iterator[dict[str, Any]]:
        """Changed files with ``filename``, ``status``, ``additions``, ``patch``…"""
        yield from self._r.paginate(f"{self._path}/files")

    def is_merged(self) -> bool:
        try:
            self._r.request("GET", f"{self._path}/merge")
        except NotFound:
            return False
        return True

    def merge(
        self,
        *,
        commit_title: str | None = None,
        commit_message: str | None = None,
        merge_method: str = "merge",
        sha: str | None = None,
    ) -> dict[str, Any]:
        """``merge_method`` is ``merge``, ``squash`` or ``rebase``. ``sha`` guards against a moved head."""
        payload: dict[str, Any] = {"merge_method": merge_method}
        for key, value in (("commit_title", commit_title), ("commit_message", commit_message), ("sha", sha)):
            if value is not None:
                payload[key] = value
        return self._r.json("PUT", f"{self._path}/merge", json=payload)

    def update_branch(self, expected_head_sha: str | None = None) -> dict[str, Any]:
        """Merge the base branch into the head branch."""
        payload = {"expected_head_sha": expected_head_sha} if expected_head_sha else {}
        return self._r.json("PUT", f"{self._path}/update-branch", json=payload)

    # --- reviews ----------------------------------------------------------
    def reviews(self) -> Iterator[PullReview]:
        for item in self._r.paginate(f"{self._path}/reviews"):
            yield PullReview(self._r, item, self._path)

    def create_review(
        self,
        event: str | None = None,
        body: str | None = None,
        comments: list[dict[str, Any]] | None = None,
        commit_id: str | None = None,
    ) -> PullReview:
        """``event`` is ``APPROVE``, ``REQUEST_CHANGES`` or ``COMMENT``; omit it for a pending review."""
        payload: dict[str, Any] = {}
        for key, value in (("event", event), ("body", body), ("comments", comments), ("commit_id", commit_id)):
            if value is not None:
                payload[key] = value
        return PullReview(self._r, self._r.json("POST", f"{self._path}/reviews", json=payload), self._path)

    def requested_reviewers(self) -> dict[str, Any]:
        """``{"users": [...], "teams": [...]}``"""
        return self._r.json("GET", f"{self._path}/requested_reviewers")

    def request_reviewers(self, reviewers: Iterable[str] = (), team_reviewers: Iterable[str] = ()) -> PullRequest:
        payload = {"reviewers": list(reviewers), "team_reviewers": list(team_reviewers)}
        self.raw = self._r.json("POST", f"{self._path}/requested_reviewers", json=payload)
        return self

    def remove_requested_reviewers(self, reviewers: Iterable[str] = (), team_reviewers: Iterable[str] = ()) -> None:
        payload = {"reviewers": list(reviewers), "team_reviewers": list(team_reviewers)}
        self._r.request("DELETE", f"{self._path}/requested_reviewers", json=payload)

    # --- review comments (comments on the diff) ---------------------------
    def review_comments(self, **params: Any) -> Iterator[ReviewComment]:
        for item in self._r.paginate(f"{self._path}/comments", params=params):
            yield ReviewComment(self._r, item)

    def create_review_comment(
        self, body: str, commit_id: str, path: str, line: int, side: str = "RIGHT", **fields: Any
    ) -> ReviewComment:
        """Comment on one line of the diff. Pass ``start_line`` for a multi-line comment."""
        payload = {"body": body, "commit_id": commit_id, "path": path, "line": line, "side": side, **fields}
        return ReviewComment(self._r, self._r.json("POST", f"{self._path}/comments", json=payload))

    def reply_to_review_comment(self, comment_id: int, body: str) -> ReviewComment:
        data = self._r.json("POST", f"{self._path}/comments/{comment_id}/replies", json={"body": body})
        return ReviewComment(self._r, data)


class PullReview(Resource):
    id: int
    state: str

    def __init__(self, requester: Any, data: dict[str, Any], pull_url: str = ""):
        super().__init__(requester, data)
        self._pull_url = pull_url

    def __repr__(self) -> str:
        return f"PullReview({self.raw.get('id')!r} {self.raw.get('state')!r})"

    @property
    def _path(self) -> str:
        return f"{self._pull_url}/reviews/{self.raw['id']}"

    @property
    def user(self) -> User:
        return User(self._r, self.raw["user"])

    def submit(self, event: str, body: str | None = None) -> PullReview:
        payload = {"event": event, **({"body": body} if body is not None else {})}
        self.raw = self._r.json("POST", f"{self._path}/events", json=payload)
        return self

    def dismiss(self, message: str) -> PullReview:
        self.raw = self._r.json("PUT", f"{self._path}/dismissals", json={"message": message})
        return self

    def delete_pending(self) -> None:
        self._r.request("DELETE", self._path)

    def comments(self) -> Iterator[ReviewComment]:
        for item in self._r.paginate(f"{self._path}/comments"):
            yield ReviewComment(self._r, item)


class ReviewComment(Resource):
    id: int
    body: str

    def __repr__(self) -> str:
        return f"ReviewComment({self.raw.get('id')!r} on {self.raw.get('path')!r})"

    @property
    def user(self) -> User:
        return User(self._r, self.raw["user"])

    def edit(self, body: str) -> ReviewComment:
        self.raw = self._r.json("PATCH", self.raw["url"], json={"body": body})
        return self

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])
