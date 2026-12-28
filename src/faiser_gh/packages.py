"""GitHub Packages: https://docs.github.com/en/rest/packages"""

from __future__ import annotations

from typing import Any, Iterator

from .models import Resource

PACKAGE_TYPES = ("npm", "maven", "rubygems", "docker", "nuget", "container")


class Package(Resource):
    id: int
    name: str
    package_type: str

    def __repr__(self) -> str:
        return f"Package({self.raw.get('package_type')}:{self.raw.get('name')!r})"

    def versions(self, state: str = "active") -> Iterator[PackageVersion]:
        """``state``: active or deleted."""
        for item in self._r.paginate(f"{self.raw['url']}/versions", params={"state": state}):
            yield PackageVersion(self._r, item)

    def delete(self) -> None:
        """Deletes the whole package (only if it has fewer than 5,000 downloads per version)."""
        self._r.request("DELETE", self.raw["url"])

    def restore(self) -> None:
        """Undo a delete within 30 days (if the namespace is still free)."""
        self._r.request("POST", f"{self.raw['url']}/restore")


class PackageVersion(Resource):
    id: int
    name: str

    def __repr__(self) -> str:
        tags = (self.raw.get("metadata") or {}).get("container", {}).get("tags")
        return f"PackageVersion({self.raw.get('name')!r}{' ' + str(tags) if tags else ''})"

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])

    def restore(self) -> None:
        self._r.request("POST", f"{self.raw['url']}/restore")


def packages_path(user: str | None, org: str | None) -> str:
    if user and org:
        raise ValueError("pass user or org, not both")
    if org:
        return f"/orgs/{org}/packages"
    if user:
        return f"/users/{user}/packages"
    return "/user/packages"


def check_type(package_type: str) -> str:
    if package_type not in PACKAGE_TYPES:
        raise ValueError(f"package_type must be one of {', '.join(PACKAGE_TYPES)}")
    return package_type


