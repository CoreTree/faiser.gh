"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .refs import Branch, Commit, Comparison, Tag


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

    # --- commits, branches, tags ------------------------------------------------
    def commits(self, **params: Any) -> Iterator[Commit]:
        """``params``: ``sha`` (branch or SHA to start from), ``path``, ``author``, ``since``, ``until``."""
        from .refs import Commit

        for item in self._r.paginate(f"/repos/{self.full_name}/commits", params=params):
            yield Commit(self._r, item)

    def commit(self, ref: str) -> Commit:
        from .refs import Commit

        return Commit(self._r, self._r.json("GET", f"/repos/{self.full_name}/commits/{ref}"))

    def compare(self, base: str, head: str) -> Comparison:
        """``head`` may be ``"user:branch"`` to compare across forks."""
        from .refs import Comparison

        return Comparison(self._r, self._r.json("GET", f"/repos/{self.full_name}/compare/{base}...{head}"))

    def branches(self, protected: bool | None = None) -> Iterator[Branch]:
        from .refs import Branch

        params = {"protected": str(protected).lower()} if protected is not None else None
        for item in self._r.paginate(f"/repos/{self.full_name}/branches", params=params):
            yield Branch(self._r, item, self.full_name)

    def branch(self, name: str) -> Branch:
        from .refs import Branch

        return Branch(self._r, self._r.json("GET", f"/repos/{self.full_name}/branches/{name}"), self.full_name)

    def merge(self, base: str, head: str, commit_message: str | None = None) -> dict[str, Any] | None:
        """Merge ``head`` into branch ``base``. Returns the merge commit, or None if already merged."""
        payload = {"base": base, "head": head, **({"commit_message": commit_message} if commit_message else {})}
        return self._r.json("POST", f"/repos/{self.full_name}/merges", json=payload)

    def tags(self) -> Iterator[Tag]:
        from .refs import Tag

        for item in self._r.paginate(f"/repos/{self.full_name}/tags"):
            yield Tag(self._r, item)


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
