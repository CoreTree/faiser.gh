"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .releases import Release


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

    # --- releases -------------------------------------------------------------
    def releases(self) -> Iterator[Release]:
        """Newest first. Drafts are included only for users with push access."""
        from .releases import Release

        for item in self._r.paginate(f"/repos/{self.full_name}/releases"):
            yield Release(self._r, item)

    def release(self, release_id: int) -> Release:
        from .releases import Release

        return Release(self._r, self._r.json("GET", f"/repos/{self.full_name}/releases/{release_id}"))

    def latest_release(self) -> Release:
        """The latest published, non-prerelease, non-draft release (raises NotFound if none)."""
        from .releases import Release

        return Release(self._r, self._r.json("GET", f"/repos/{self.full_name}/releases/latest"))

    def release_by_tag(self, tag: str) -> Release:
        from .releases import Release

        return Release(self._r, self._r.json("GET", f"/repos/{self.full_name}/releases/tags/{tag}"))

    def create_release(
        self,
        tag_name: str,
        name: str | None = None,
        body: str | None = None,
        *,
        draft: bool = False,
        prerelease: bool = False,
        **fields: Any,
    ) -> Release:
        """``fields``: ``target_commitish``, ``generate_release_notes``, ``make_latest``, ``discussion_category_name``."""
        from .releases import Release

        payload: dict[str, Any] = {"tag_name": tag_name, "draft": draft, "prerelease": prerelease, **fields}
        if name is not None:
            payload["name"] = name
        if body is not None:
            payload["body"] = body
        return Release(self._r, self._r.json("POST", f"/repos/{self.full_name}/releases", json=payload))

    def generate_release_notes(self, tag_name: str, **fields: Any) -> dict[str, Any]:
        """``{"name", "body"}`` as GitHub would write them; ``fields``: ``previous_tag_name``, ``target_commitish``."""
        return self._r.json(
            "POST", f"/repos/{self.full_name}/releases/generate-notes", json={"tag_name": tag_name, **fields}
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
