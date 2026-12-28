"""Deployments, environments and GitHub Pages.

https://docs.github.com/en/rest/deployments, https://docs.github.com/en/rest/pages
"""

from __future__ import annotations

from typing import Any, Iterator

from .models import Resource, User


class Deployment(Resource):
    id: int
    ref: str
    environment: str

    def __repr__(self) -> str:
        return f"Deployment({self.raw.get('id')} {self.raw.get('ref')!r} -> {self.raw.get('environment')!r})"

    @property
    def creator(self) -> User | None:
        return User(self._r, self.raw["creator"]) if self.raw.get("creator") else None

    def statuses(self) -> Iterator[dict[str, Any]]:
        """Newest first; ``state`` is error, failure, inactive, in_progress, queued, pending or success."""
        yield from self._r.paginate(self.raw["statuses_url"])

    def create_status(self, state: str, **fields: Any) -> dict[str, Any]:
        """``fields``: ``log_url``, ``environment_url``, ``description``, ``environment``, ``auto_inactive``."""
        return self._r.json("POST", self.raw["statuses_url"], json={"state": state, **fields})

    def delete(self) -> None:
        """Only inactive deployments can be deleted (mark them ``inactive`` first)."""
        self._r.request("DELETE", self.raw["url"])


class Environment(Resource):
    id: int
    name: str

    def __repr__(self) -> str:
        return f"Environment({self.raw.get('name')!r})"


class Pages:
    """GitHub Pages for one repository, reached through ``repo.pages``."""

    def __init__(self, requester: Any, full_name: str):
        self._r = requester
        self._path = f"/repos/{full_name}/pages"

    def __repr__(self) -> str:
        return f"Pages({self._path[7:-6]!r})"

    def info(self) -> dict[str, Any] | None:
        """Site settings (``html_url``, ``source``, ``build_type``, ``https_enforced``…), or None if Pages is off."""
        from .errors import NotFound

        try:
            return self._r.json("GET", self._path)
        except NotFound:
            return None

    def enable(self, branch: str | None = None, path: str = "/", build_type: str | None = None) -> dict[str, Any]:
        """Publish from ``branch``/``path``, or ``build_type="workflow"`` to publish from Actions."""
        payload: dict[str, Any] = {}
        if branch:
            payload["source"] = {"branch": branch, "path": path}
        if build_type:
            payload["build_type"] = build_type
        return self._r.json("POST", self._path, json=payload)

    def update(self, **fields: Any) -> None:
        """``cname``, ``https_enforced``, ``build_type``, ``source``."""
        self._r.request("PUT", self._path, json=fields)

    def disable(self) -> None:
        self._r.request("DELETE", self._path)

    def builds(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self._path}/builds")

    def latest_build(self) -> dict[str, Any]:
        return self._r.json("GET", f"{self._path}/builds/latest")

    def request_build(self) -> dict[str, Any]:
        """Rebuild a branch-published site without a new commit."""
        return self._r.json("POST", f"{self._path}/builds")

    def health(self) -> dict[str, Any] | None:
        """DNS health of the custom domain. GitHub answers 202 (None here) while it computes."""
        resp = self._r.request("GET", f"{self._path}/health")
        return resp.json() if resp.status_code == 200 and resp.content else None
