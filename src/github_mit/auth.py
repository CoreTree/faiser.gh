"""Ways to authenticate.

Every auth object exposes ``headers() -> dict`` and the client calls it before each
request, so tokens that expire (GitHub App installation tokens) can refresh themselves.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from typing import Protocol


from .errors import AuthError


class Auth(Protocol):
    def headers(self) -> dict[str, str]: ...


class NoAuth:
    """Anonymous access (60 requests/hour, public data only)."""

    def headers(self) -> dict[str, str]:
        return {}


class Token:
    """A personal access token (classic or fine-grained), or any other bearer token."""

    def __init__(self, token: str):
        if not token:
            raise AuthError("empty token")
        self._token = token

    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    def __repr__(self) -> str:  # never leak the token in logs/tracebacks
        return "Token(****)"

    @classmethod
    def from_env(cls, *names: str) -> Token:
        """Read the first set variable of ``names`` (default: GH_TOKEN, GITHUB_TOKEN)."""
        for name in names or ("GH_TOKEN", "GITHUB_TOKEN"):
            if value := os.environ.get(name):
                return cls(value)
        raise AuthError(f"none of {', '.join(names or ('GH_TOKEN', 'GITHUB_TOKEN'))} is set")

    @classmethod
    def from_gh_cli(cls, hostname: str = "github.com", executable: str = "gh") -> Token:
        """Borrow the token of a logged-in GitHub CLI (`gh auth token`)."""
        exe = shutil.which(executable)
        if exe is None:
            raise AuthError(f"`{executable}` was not found on PATH")
        proc = subprocess.run(
            [exe, "auth", "token", "--hostname", hostname],
            capture_output=True,
            text=True,
            timeout=30,
        )
        token = proc.stdout.strip()
        if proc.returncode != 0 or not token:
            raise AuthError(f"`gh auth token` failed: {proc.stderr.strip() or 'no token'}")
        return cls(token)


class AppInstallation:
    """Authenticate as a GitHub App installation.

    Signs a short-lived JWT with the app's private key, exchanges it for an
    installation token, and refreshes that token shortly before it expires.
    Requires the ``app`` extra: ``pip install github-py-mit[app]``.
    """

    def __init__(
        self,
        app_id: int | str,
        private_key: str,
        installation_id: int,
        base_url: str = "https://api.github.com",
    ):
        self.app_id = str(app_id)
        self._private_key = private_key
        self.installation_id = installation_id
        self.base_url = base_url.rstrip("/")
        self._token: str | None = None
        self._expires_at = 0.0

    def app_jwt(self) -> str:
        try:
            import jwt  # pyjwt
        except ImportError as exc:  # pragma: no cover
            raise AuthError("GitHub App auth needs `pip install github-py-mit[app]`") from exc
        now = int(time.time())
        # iat is backdated 60s to tolerate clock drift; GitHub caps exp at 10 min.
        payload = {"iat": now - 60, "exp": now + 9 * 60, "iss": self.app_id}
        return jwt.encode(payload, self._private_key, algorithm="RS256")

    def headers(self) -> dict[str, str]:
        if self._token is None or time.time() > self._expires_at - 60:
            self._refresh()
        return {"Authorization": f"Bearer {self._token}"}

    def _refresh(self) -> None:
        import requests
        from datetime import datetime

        resp = requests.post(
            f"{self.base_url}/app/installations/{self.installation_id}/access_tokens",
            headers={
                "Authorization": f"Bearer {self.app_jwt()}",
                "Accept": "application/vnd.github+json",
            },
            timeout=30,
        )
        if resp.status_code != 201:
            raise AuthError(f"installation token request failed: {resp.status_code} {resp.text}")
        data = resp.json()
        self._token = data["token"]
        self._expires_at = datetime.fromisoformat(data["expires_at"].replace("Z", "+00:00")).timestamp()

    def __repr__(self) -> str:
        return f"AppInstallation(app_id={self.app_id!r}, installation_id={self.installation_id!r})"
