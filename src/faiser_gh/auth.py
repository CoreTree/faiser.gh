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

    @classmethod
    def from_device_flow(cls, client_id: str, scopes: tuple[str, ...] | list[str] = (), **kwargs: object) -> Token:
        """Log a user in interactively with the OAuth device flow. See :func:`device_flow`."""
        return device_flow(client_id, scopes, **kwargs)  # type: ignore[arg-type]


class App:
    """Authenticate as the GitHub App itself (a signed JWT), for ``/app`` endpoints:
    listing installations, minting installation tokens, reading app metadata.

    Requires the ``app`` extra: ``pip install github-py-mit[app]``.
    """

    def __init__(self, app_id: int | str, private_key: str):
        self.app_id = str(app_id)
        self._private_key = private_key
        self._jwt: str | None = None
        self._jwt_exp = 0.0

    def jwt(self) -> str:
        """A JWT valid for about 9 minutes; cached and re-signed a minute before it expires."""
        if self._jwt is None or time.time() > self._jwt_exp - 60:
            try:
                import jwt  # pyjwt
            except ImportError as exc:  # pragma: no cover
                raise AuthError("GitHub App auth needs `pip install github-py-mit[app]`") from exc
            now = int(time.time())
            # iat is backdated 60s to tolerate clock drift; GitHub caps exp at 10 min.
            payload = {"iat": now - 60, "exp": now + 9 * 60, "iss": self.app_id}
            self._jwt = jwt.encode(payload, self._private_key, algorithm="RS256")
            self._jwt_exp = now + 9 * 60
        return self._jwt

    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.jwt()}"}

    def installation(self, installation_id: int, base_url: str = "https://api.github.com") -> AppInstallation:
        return AppInstallation(self.app_id, self._private_key, installation_id, base_url=base_url, app=self)

    def __repr__(self) -> str:
        return f"App(app_id={self.app_id!r})"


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
        *,
        app: App | None = None,
    ):
        self.app = app or App(app_id, private_key)
        self.app_id = self.app.app_id
        self.installation_id = installation_id
        self.base_url = base_url.rstrip("/")
        self._token: str | None = None
        self._expires_at = 0.0

    def app_jwt(self) -> str:
        return self.app.jwt()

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


class DeviceCode:
    """What to show the user during the device flow."""

    def __init__(self, data: dict[str, object]):
        self.user_code = str(data["user_code"])
        self.verification_uri = str(data["verification_uri"])
        self.expires_in = int(data["expires_in"])  # type: ignore[arg-type]
        self.interval = int(data.get("interval", 5))  # type: ignore[arg-type]
        self.device_code = str(data["device_code"])

    def __repr__(self) -> str:  # never print the device code
        return f"DeviceCode(user_code={self.user_code!r}, verification_uri={self.verification_uri!r})"


def _default_prompt(code: DeviceCode) -> None:
    print(f"Open {code.verification_uri} and enter the code {code.user_code}")


def device_flow(
    client_id: str,
    scopes: tuple[str, ...] | list[str] = (),
    *,
    host: str = "https://github.com",
    prompt: object = _default_prompt,
    sleep: object = time.sleep,
) -> Token:
    """OAuth device flow: shows a code, waits while the user approves in a browser, returns a Token.

    ``client_id`` is your OAuth App's (or GitHub App's) client id, with device flow enabled.
    ``prompt`` receives a :class:`DeviceCode`; the default prints instructions.
    """
    import requests

    host = host.rstrip("/")
    accept = {"Accept": "application/json"}
    resp = requests.post(
        f"{host}/login/device/code",
        data={"client_id": client_id, "scope": " ".join(scopes)},
        headers=accept,
        timeout=30,
    )
    data = resp.json() if resp.content else {}
    if resp.status_code != 200 or "device_code" not in data:
        raise AuthError(f"device code request failed: {data.get('error_description') or resp.status_code}")
    code = DeviceCode(data)
    prompt(code)  # type: ignore[operator]

    interval = code.interval
    deadline = time.time() + code.expires_in
    while time.time() < deadline:
        sleep(interval)  # type: ignore[operator]
        poll = requests.post(
            f"{host}/login/oauth/access_token",
            data={
                "client_id": client_id,
                "device_code": code.device_code,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            },
            headers=accept,
            timeout=30,
        ).json()
        if "access_token" in poll:
            return Token(poll["access_token"])
        error = poll.get("error")
        if error == "authorization_pending":
            continue
        if error == "slow_down":
            interval = int(poll.get("interval", interval + 5))
            continue
        raise AuthError(f"device flow failed: {poll.get('error_description') or error}")
    raise AuthError("device flow failed: the code expired before it was approved")
