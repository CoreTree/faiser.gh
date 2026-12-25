"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .labels import Label, Milestone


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

    # --- labels and milestones -------------------------------------------------
    def labels(self) -> Iterator[Label]:
        from .labels import Label

        for item in self._r.paginate(f"/repos/{self.full_name}/labels"):
            yield Label(self._r, item)

    def label(self, name: str) -> Label:
        from .labels import Label, label_path

        return Label(self._r, self._r.json("GET", f"/repos/{self.full_name}/labels/{label_path(name)}"))

    def create_label(self, name: str, color: str = "ededed", description: str | None = None) -> Label:
        """``color`` is a hex code without ``#``."""
        from .labels import Label

        payload = {"name": name, "color": color.lstrip("#"), **({"description": description} if description else {})}
        return Label(self._r, self._r.json("POST", f"/repos/{self.full_name}/labels", json=payload))

    def milestones(self, state: str = "open", **params: Any) -> Iterator[Milestone]:
        """``params``: ``sort`` (due_on/completeness), ``direction``."""
        from .labels import Milestone

        for item in self._r.paginate(f"/repos/{self.full_name}/milestones", params={"state": state, **params}):
            yield Milestone(self._r, item)

    def milestone(self, number: int) -> Milestone:
        from .labels import Milestone

        return Milestone(self._r, self._r.json("GET", f"/repos/{self.full_name}/milestones/{number}"))

    def create_milestone(self, title: str, **fields: Any) -> Milestone:
        """``fields``: ``state``, ``description``, ``due_on`` (ISO 8601)."""
        from .labels import Milestone

        return Milestone(
            self._r, self._r.json("POST", f"/repos/{self.full_name}/milestones", json={"title": title, **fields})
        )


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

    # --- labels -----------------------------------------------------------------
    def labels(self) -> list[Label]:
        """The issue's labels as fetched (no request)."""
        from .labels import Label

        return [Label(self._r, item) for item in self.raw.get("labels", [])]

    def add_labels(self, *names: str) -> list[Label]:
        from .labels import Label

        data = self._r.json("POST", f"{self.raw['url']}/labels", json={"labels": list(names)})
        self.raw["labels"] = data
        return [Label(self._r, item) for item in data]

    def set_labels(self, *names: str) -> list[Label]:
        """Replace all labels (no names clears them)."""
        from .labels import Label

        data = self._r.json("PUT", f"{self.raw['url']}/labels", json={"labels": list(names)})
        self.raw["labels"] = data
        return [Label(self._r, item) for item in data]

    def remove_label(self, name: str) -> list[Label]:
        from .labels import Label, label_path

        data = self._r.json("DELETE", f"{self.raw['url']}/labels/{label_path(name)}")
        self.raw["labels"] = data
        return [Label(self._r, item) for item in data]

    @property
    def milestone(self) -> Milestone | None:
        from .labels import Milestone

        return Milestone(self._r, self.raw["milestone"]) if self.raw.get("milestone") else None
