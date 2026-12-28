"""Organizations and teams: https://docs.github.com/en/rest/orgs, https://docs.github.com/en/rest/teams"""

from __future__ import annotations

from typing import Any, Iterator

from .errors import NotFound
from .models import Repository, Resource, User


class Organization(Resource):
    login: str
    id: int

    def __repr__(self) -> str:
        return f"Organization({self.raw.get('login')!r})"

    @property
    def _path(self) -> str:
        return f"/orgs/{self.raw['login']}"

    def edit(self, **fields: Any) -> Organization:
        self.raw = self._r.json("PATCH", self._path, json=fields)
        return self

    # --- repositories -----------------------------------------------------
    def repos(self, type: str = "all", **params: Any) -> Iterator[Repository]:
        """``type``: all, public, private, forks, sources, member."""
        for item in self._r.paginate(f"{self._path}/repos", params={"type": type, **params}):
            yield Repository(self._r, item)

    def create_repo(self, name: str, **fields: Any) -> Repository:
        """``fields``: ``private``, ``visibility``, ``description``, ``auto_init``, ``team_id``…"""
        return Repository(self._r, self._r.json("POST", f"{self._path}/repos", json={"name": name, **fields}))

    # --- people -----------------------------------------------------------
    def members(self, role: str = "all", **params: Any) -> Iterator[User]:
        """``role``: all, admin, member. ``params``: ``filter`` (``2fa_disabled``)."""
        for item in self._r.paginate(f"{self._path}/members", params={"role": role, **params}):
            yield User(self._r, item)

    def public_members(self) -> Iterator[User]:
        for item in self._r.paginate(f"{self._path}/public_members"):
            yield User(self._r, item)

    def has_member(self, login: str) -> bool:
        """Non-members of the org only see public membership."""
        try:
            self._r.request("GET", f"{self._path}/members/{login}")
        except NotFound:
            return False
        return True

    def membership(self, login: str) -> dict[str, Any]:
        """``{"state": "active"|"pending", "role": "admin"|"member", ...}``"""
        return self._r.json("GET", f"{self._path}/memberships/{login}")

    def set_membership(self, login: str, role: str = "member") -> dict[str, Any]:
        """Invite, or change the role of, a user."""
        return self._r.json("PUT", f"{self._path}/memberships/{login}", json={"role": role})

    def remove_member(self, login: str) -> None:
        self._r.request("DELETE", f"{self._path}/members/{login}")

    def outside_collaborators(self) -> Iterator[User]:
        for item in self._r.paginate(f"{self._path}/outside_collaborators"):
            yield User(self._r, item)

    def invitations(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self._path}/invitations")

    # --- teams ------------------------------------------------------------
    def teams(self) -> Iterator[Team]:
        for item in self._r.paginate(f"{self._path}/teams"):
            yield Team(self._r, item, self.raw["login"])

    def team(self, slug: str) -> Team:
        return Team(self._r, self._r.json("GET", f"{self._path}/teams/{slug}"), self.raw["login"])

    def create_team(self, name: str, **fields: Any) -> Team:
        """``fields``: ``description``, ``privacy`` (secret/closed), ``parent_team_id``, ``maintainers``…"""
        data = self._r.json("POST", f"{self._path}/teams", json={"name": name, **fields})
        return Team(self._r, data, self.raw["login"])


class Team(Resource):
    slug: str
    id: int

    def __init__(self, requester: Any, data: dict[str, Any], org: str | None = None):
        super().__init__(requester, data)
        self._org = org or (data.get("organization") or {}).get("login") or data["html_url"].split("/")[-3]

    def __repr__(self) -> str:
        return f"Team({self._org}/{self.raw.get('slug')})"

    @property
    def _path(self) -> str:
        return f"/orgs/{self._org}/teams/{self.raw['slug']}"

    def edit(self, **fields: Any) -> Team:
        self.raw = self._r.json("PATCH", self._path, json=fields)
        return self

    def delete(self) -> None:
        self._r.request("DELETE", self._path)

    def members(self, role: str = "all") -> Iterator[User]:
        """``role``: all, member, maintainer. Includes child-team members."""
        for item in self._r.paginate(f"{self._path}/members", params={"role": role}):
            yield User(self._r, item)

    def membership(self, login: str) -> dict[str, Any]:
        return self._r.json("GET", f"{self._path}/memberships/{login}")

    def add_member(self, login: str, role: str = "member") -> dict[str, Any]:
        """Adds (or invites to the org first). ``role``: member or maintainer."""
        return self._r.json("PUT", f"{self._path}/memberships/{login}", json={"role": role})

    def remove_member(self, login: str) -> None:
        self._r.request("DELETE", f"{self._path}/memberships/{login}")

    def repos(self) -> Iterator[Repository]:
        for item in self._r.paginate(f"{self._path}/repos"):
            yield Repository(self._r, item)

    def add_repo(self, full_name: str, permission: str = "push") -> None:
        """``permission``: pull, triage, push, maintain, admin, or a custom role name."""
        self._r.request("PUT", f"{self._path}/repos/{full_name}", json={"permission": permission})

    def remove_repo(self, full_name: str) -> None:
        self._r.request("DELETE", f"{self._path}/repos/{full_name}")

    def child_teams(self) -> Iterator[Team]:
        for item in self._r.paginate(f"{self._path}/teams"):
            yield Team(self._r, item, self._org)
