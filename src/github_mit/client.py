from __future__ import annotations

from typing import Any, Iterator

import requests

from ._http import DEFAULT_API_VERSION, DEFAULT_BASE_URL, RateLimit, Requester
from .auth import Auth
from .models import Repository, User


class GitHub:
    """Entry point.

    >>> gh = GitHub(Token.from_env())
    >>> gh.repo("python/cpython").stargazers_count

    For GitHub Enterprise Server pass ``base_url="https://HOST/api/v3"``.
    Anything not wrapped yet is reachable through :meth:`request` and :meth:`paginate`.
    """

    def __init__(
        self,
        auth: Auth | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        api_version: str | None = DEFAULT_API_VERSION,
        timeout: float = 30.0,
        session: requests.Session | None = None,
    ):
        self._r = Requester(auth, base_url, api_version, timeout, session)

    # --- resources -------------------------------------------------------
    def me(self) -> User:
        """The authenticated user."""
        return User(self._r, self._r.json("GET", "/user"))

    def user(self, login: str) -> User:
        return User(self._r, self._r.json("GET", f"/users/{login}"))

    def repo(self, full_name: str) -> Repository:
        """``full_name`` is ``"owner/name"``."""
        return Repository(self._r, self._r.json("GET", f"/repos/{full_name}"))

    # --- meta and utilities -------------------------------------------------
    def rate_limit_status(self) -> dict[str, Any]:
        """Every rate-limit bucket (``core``, ``search``, ``graphql``, ``code_search``…) with
        ``limit``, ``remaining``, ``reset``. This request does not count against the limit."""
        return self._r.json("GET", "/rate_limit")["resources"]

    def meta(self) -> dict[str, Any]:
        """GitHub's IP ranges (``hooks``, ``actions``, ``git``…) and SSH host key fingerprints."""
        return self._r.json("GET", "/meta")

    def api_versions(self) -> list[str]:
        """REST API versions this server supports, e.g. ``["2022-11-28", "2026-03-10"]``."""
        return self._r.json("GET", "/versions")

    def zen(self) -> str:
        return self._r.request("GET", "/zen").text

    def render_markdown(self, text: str, mode: str = "markdown", context: str | None = None) -> str:
        """Render to HTML. ``mode="gfm"`` with ``context="owner/repo"`` links issues and mentions."""
        payload: dict[str, Any] = {"text": text, "mode": mode}
        if context:
            payload["context"] = context
        return self._r.request("POST", "/markdown", json=payload).text

    def licenses(self, featured: bool | None = None) -> list[dict[str, Any]]:
        """Commonly used licenses: ``key``, ``name``, ``spdx_id``."""
        params = {"featured": str(featured).lower()} if featured is not None else None
        return list(self._r.paginate("/licenses", params=params))

    def license(self, key: str) -> dict[str, Any]:
        """Full license text in ``body``, plus ``permissions``, ``conditions``, ``limitations``."""
        return self._r.json("GET", f"/licenses/{key}")

    def gitignore_templates(self) -> list[str]:
        return self._r.json("GET", "/gitignore/templates")

    def gitignore_template(self, name: str) -> str:
        """The template's text, e.g. ``gitignore_template("Python")``."""
        return self._r.json("GET", f"/gitignore/templates/{name}")["source"]

    def emojis(self) -> dict[str, str]:
        """Emoji name → image URL."""
        return self._r.json("GET", "/emojis")

    def search_repos(self, query: str, **params: Any) -> Iterator[Repository]:
        for item in self._r.paginate("/search/repositories", params={"q": query, **params}, item_key="items"):
            yield Repository(self._r, item)

    # --- escape hatches --------------------------------------------------
    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        """Call any endpoint and get decoded JSON back (or None for empty bodies)."""
        return self._r.json(method, path, **kwargs)

    def request_raw(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        """Like :meth:`request` but returns the ``requests.Response`` (for non-JSON bodies, headers)."""
        return self._r.request(method, path, **kwargs)

    def paginate(self, path: str, **kwargs: Any) -> Iterator[Any]:
        return self._r.paginate(path, **kwargs)

    @property
    def requester(self) -> Requester:
        """The transport, for constructing models yourself: ``Repository(gh.requester, data)``."""
        return self._r

    @property
    def rate_limit(self) -> RateLimit:
        """Rate-limit state from the most recent response."""
        return self._r.rate_limit

    def close(self) -> None:
        self._r.session.close()

    def __enter__(self) -> GitHub:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
