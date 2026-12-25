"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .checks import CheckRun, CheckSuite, CombinedStatus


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

    # --- checks and statuses ----------------------------------------------------
    def check_runs(self, ref: str, **params: Any) -> Iterator[CheckRun]:
        """Check runs for a SHA, branch or tag. ``params``: ``check_name``, ``status``, ``filter`` (latest/all), ``app_id``."""
        from .checks import CheckRun

        url = f"/repos/{self.full_name}/commits/{ref}/check-runs"
        for item in self._r.paginate(url, params=params, item_key="check_runs"):
            yield CheckRun(self._r, item)

    def check_run(self, check_run_id: int) -> CheckRun:
        from .checks import CheckRun

        return CheckRun(self._r, self._r.json("GET", f"/repos/{self.full_name}/check-runs/{check_run_id}"))

    def create_check_run(self, name: str, head_sha: str, **fields: Any) -> CheckRun:
        """GitHub App only. ``fields``: ``status``, ``conclusion``, ``details_url``, ``external_id``, ``output``…"""
        from .checks import CheckRun

        payload = {"name": name, "head_sha": head_sha, **fields}
        return CheckRun(self._r, self._r.json("POST", f"/repos/{self.full_name}/check-runs", json=payload))

    def check_suites(self, ref: str, **params: Any) -> Iterator[CheckSuite]:
        """``params``: ``app_id``, ``check_name``."""
        from .checks import CheckSuite

        url = f"/repos/{self.full_name}/commits/{ref}/check-suites"
        for item in self._r.paginate(url, params=params, item_key="check_suites"):
            yield CheckSuite(self._r, item)

    def check_suite(self, check_suite_id: int) -> CheckSuite:
        from .checks import CheckSuite

        return CheckSuite(self._r, self._r.json("GET", f"/repos/{self.full_name}/check-suites/{check_suite_id}"))

    def statuses(self, ref: str) -> Iterator[dict[str, Any]]:
        """Every status posted for ``ref``, newest first."""
        yield from self._r.paginate(f"/repos/{self.full_name}/commits/{ref}/statuses")

    def combined_status(self, ref: str) -> CombinedStatus:
        """The latest status per context, rolled up into one ``state``."""
        from .checks import CombinedStatus

        return CombinedStatus(self._r, self._r.json("GET", f"/repos/{self.full_name}/commits/{ref}/status"))

    def create_status(
        self,
        sha: str,
        state: str,
        context: str = "default",
        description: str | None = None,
        target_url: str | None = None,
    ) -> dict[str, Any]:
        """``state``: error, failure, pending, success."""
        payload: dict[str, Any] = {"state": state, "context": context}
        if description is not None:
            payload["description"] = description
        if target_url is not None:
            payload["target_url"] = target_url
        return self._r.json("POST", f"/repos/{self.full_name}/statuses/{sha}", json=payload)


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
