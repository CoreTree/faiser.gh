"""Commits, branches and tags.

https://docs.github.com/en/rest/commits, https://docs.github.com/en/rest/branches,
https://docs.github.com/en/rest/repos/repos#list-repository-tags
"""

from __future__ import annotations

from typing import Any, Iterator

from .models import Resource, User


class Commit(Resource):
    sha: str

    def __repr__(self) -> str:
        msg = (self.raw.get("commit") or {}).get("message", "").split("\n", 1)[0]
        return f"Commit({self.raw.get('sha', '')[:7]} {msg!r})"

    @property
    def message(self) -> str:
        return self.raw["commit"]["message"]

    @property
    def author(self) -> User | None:
        """The GitHub account of the author, or None if the email matches no account."""
        return User(self._r, self.raw["author"]) if self.raw.get("author") else None

    @property
    def files(self) -> list[dict[str, Any]]:
        """Changed files (only present on a single-commit fetch, capped at 300)."""
        return self.raw.get("files", [])

    def comments(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self.raw['url']}/comments")

    def create_comment(self, body: str, path: str | None = None, line: int | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"body": body}
        if path is not None:
            payload["path"] = path
        if line is not None:
            payload["line"] = line
        return self._r.json("POST", f"{self.raw['url']}/comments", json=payload)


class Comparison(Resource):
    """Result of comparing two refs: ``status``, ``ahead_by``, ``behind_by``, ``files``…"""

    status: str

    def __repr__(self) -> str:
        return f"Comparison({self.raw.get('status')!r} +{self.raw.get('ahead_by')} -{self.raw.get('behind_by')})"

    @property
    def commits(self) -> list[Commit]:
        return [Commit(self._r, c) for c in self.raw.get("commits", [])]


class Branch(Resource):
    name: str

    def __init__(self, requester: Any, data: dict[str, Any], repo_full_name: str):
        super().__init__(requester, data)
        self._repo = repo_full_name

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Branch) and (self._repo, self.name) == (other._repo, other.name)

    def __hash__(self) -> int:
        return hash((Branch, self._repo, self.raw.get("name")))

    def __repr__(self) -> str:
        return f"Branch({self.raw.get('name')!r})"

    @property
    def _path(self) -> str:
        return f"/repos/{self._repo}/branches/{self.raw['name']}"

    @property
    def sha(self) -> str:
        return self.raw["commit"]["sha"]

    def rename(self, new_name: str) -> Branch:
        data = self._r.json("POST", f"{self._path}/rename", json={"new_name": new_name})
        return Branch(self._r, data, self._repo)

    def protection(self) -> dict[str, Any]:
        return self._r.json("GET", f"{self._path}/protection")

    def set_protection(
        self,
        *,
        required_status_checks: dict[str, Any] | None = None,
        enforce_admins: bool | None = None,
        required_pull_request_reviews: dict[str, Any] | None = None,
        restrictions: dict[str, Any] | None = None,
        **fields: Any,
    ) -> dict[str, Any]:
        """Replace branch protection. The four named keys are required by GitHub (``None`` disables each)."""
        payload = {
            "required_status_checks": required_status_checks,
            "enforce_admins": enforce_admins,
            "required_pull_request_reviews": required_pull_request_reviews,
            "restrictions": restrictions,
            **fields,
        }
        return self._r.json("PUT", f"{self._path}/protection", json=payload)

    def remove_protection(self) -> None:
        self._r.request("DELETE", f"{self._path}/protection")


class Tag(Resource):
    """A lightweight entry from the tags list: ``name``, ``commit``, ``zipball_url``…"""

    name: str

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Tag) and self.raw.get("name") == other.raw.get("name") and \
            self.raw.get("commit") == other.raw.get("commit")

    def __hash__(self) -> int:
        return hash((Tag, self.raw.get("name")))

    def __repr__(self) -> str:
        return f"Tag({self.raw.get('name')!r})"

    @property
    def sha(self) -> str:
        return self.raw["commit"]["sha"]
