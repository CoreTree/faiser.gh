"""GitHub Apps: https://docs.github.com/en/rest/apps

Most of these need the client to authenticate *as the app* (``GitHub(App(...))``);
``installation_repos`` needs an installation token (``GitHub(AppInstallation(...))``).
"""

from __future__ import annotations

from typing import Any

from .models import Resource


class Installation(Resource):
    id: int
    app_id: int

    def __repr__(self) -> str:
        account = (self.raw.get("account") or {}).get("login")
        return f"Installation({self.raw.get('id')} on {account!r})"

    @property
    def account_login(self) -> str | None:
        return (self.raw.get("account") or {}).get("login")

    def create_token(
        self, repositories: list[str] | None = None, permissions: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """``{"token", "expires_at", "permissions", ...}``, optionally narrowed to some repos and permissions."""
        return create_installation_token(self._r, self.raw["id"], repositories, permissions)

    def suspend(self) -> None:
        self._r.request("PUT", f"/app/installations/{self.raw['id']}/suspended")

    def unsuspend(self) -> None:
        self._r.request("DELETE", f"/app/installations/{self.raw['id']}/suspended")

    def delete(self) -> None:
        """Uninstall the app from this account."""
        self._r.request("DELETE", f"/app/installations/{self.raw['id']}")


def create_installation_token(
    requester: Any, installation_id: int, repositories: list[str] | None, permissions: dict[str, str] | None
) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if repositories:
        payload["repositories"] = repositories
    if permissions:
        payload["permissions"] = permissions
    return requester.json("POST", f"/app/installations/{installation_id}/access_tokens", json=payload)
