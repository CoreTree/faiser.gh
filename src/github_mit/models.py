"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .contents import Content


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

    # --- contents -------------------------------------------------------------
    def contents(self, path: str = "", ref: str | None = None) -> Content | list[Content]:
        """A file (a :class:`Content`) or a directory (a list of them). ``ref``: branch, tag or SHA."""
        from .contents import Content

        params = {"ref": ref} if ref else None
        data = self._r.json("GET", f"/repos/{self.full_name}/contents/{path.strip('/')}", params=params)
        if isinstance(data, list):
            return [Content(self._r, item) for item in data]
        return Content(self._r, data)

    def file(self, path: str, ref: str | None = None) -> Content:
        """Like :meth:`contents` but insists on a file."""
        item = self.contents(path, ref)
        if isinstance(item, list) or not item.is_file:
            raise ValueError(f"{path!r} is not a file")
        return item

    def readme(self, ref: str | None = None, dir: str = "") -> Content:
        from .contents import Content

        path = f"/repos/{self.full_name}/readme" + (f"/{dir.strip('/')}" if dir else "")
        return Content(self._r, self._r.json("GET", path, params={"ref": ref} if ref else None))

    def put_file(
        self,
        path: str,
        message: str,
        content: bytes | str,
        *,
        sha: str | None = None,
        branch: str | None = None,
        committer: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Create a file, or update one (pass its current blob ``sha``). Returns ``{"content", "commit"}``."""
        from .contents import commit_payload, encode

        payload = commit_payload(message, branch, committer, content=encode(content), sha=sha)
        return self._r.json("PUT", f"/repos/{self.full_name}/contents/{path.strip('/')}", json=payload)

    def delete_file(
        self, path: str, message: str, sha: str, *, branch: str | None = None, committer: dict[str, str] | None = None
    ) -> dict[str, Any]:
        from .contents import commit_payload

        payload = commit_payload(message, branch, committer, sha=sha)
        return self._r.json("DELETE", f"/repos/{self.full_name}/contents/{path.strip('/')}", json=payload)

    def raw_file(self, path: str, ref: str | None = None) -> bytes:
        """File bytes via the raw media type; works for files up to 100 MB."""
        resp = self._r.request(
            "GET",
            f"/repos/{self.full_name}/contents/{path.strip('/')}",
            params={"ref": ref} if ref else None,
            headers={"Accept": "application/vnd.github.raw+json"},
        )
        return resp.content

    def archive(self, format: str = "tarball", ref: str = "") -> bytes:
        """The repository as a ``tarball`` or ``zipball`` (follows the redirect to codeload)."""
        if format not in ("tarball", "zipball"):
            raise ValueError("format must be 'tarball' or 'zipball'")
        path = f"/repos/{self.full_name}/{format}" + (f"/{ref}" if ref else "")
        return self._r.request("GET", path).content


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
