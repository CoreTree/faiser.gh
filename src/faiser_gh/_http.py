"""Low-level transport: headers, error mapping, pagination, rate-limit bookkeeping."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterator

import requests

from . import errors
from .auth import Auth, NoAuth

DEFAULT_BASE_URL = "https://api.github.com"
DEFAULT_API_VERSION = "2026-03-10"
USER_AGENT = "github-py-mit"


@dataclass
class RateLimit:
    limit: int | None = None
    remaining: int | None = None
    reset_at: int | None = None  # Unix timestamp
    resource: str | None = None


class Requester:
    def __init__(
        self,
        auth: Auth | None = None,
        base_url: str = DEFAULT_BASE_URL,
        api_version: str | None = DEFAULT_API_VERSION,
        timeout: float = 30.0,
        session: requests.Session | None = None,
        user_agent: str = USER_AGENT,
    ):
        self.auth = auth or NoAuth()
        self.base_url = base_url.rstrip("/")
        self.api_version = api_version
        self.timeout = timeout
        self.session = session or requests.Session()
        self.user_agent = user_agent
        self.rate_limit = RateLimit()

    def url(self, path: str) -> str:
        if path.startswith(("http://", "https://")):
            return path
        return f"{self.base_url}/{path.lstrip('/')}"

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
        data: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        """``data`` sends a raw body (e.g. a release asset); set ``Content-Type`` in ``headers``."""
        hdrs = {"Accept": "application/vnd.github+json", "User-Agent": self.user_agent}
        if self.api_version:
            hdrs["X-GitHub-Api-Version"] = self.api_version
        hdrs.update(self.auth.headers())
        hdrs.update(headers or {})

        resp = self.session.request(
            method, self.url(path), params=params, json=json, headers=hdrs, timeout=self.timeout,
            **({"data": data} if data is not None else {}),
        )
        self._record_rate_limit(resp)
        if resp.status_code >= 400:
            raise self._error_for(resp)
        return resp

    def json(self, method: str, path: str, **kwargs: Any) -> Any:
        resp = self.request(method, path, **kwargs)
        return resp.json() if resp.content else None

    def paginate(
        self, path: str, *, params: dict[str, Any] | None = None, item_key: str | None = None
    ) -> Iterator[Any]:
        """Yield items across pages by following the ``Link: rel="next"`` header.

        ``item_key`` is for endpoints that wrap the list, e.g. search (``"items"``).
        """
        params = {"per_page": 100, **(params or {})}
        url: str | None = path
        while url:
            resp = self.request("GET", url, params=params)
            data = resp.json()
            yield from (data[item_key] if item_key else data)
            url = resp.links.get("next", {}).get("url")
            params = None  # the next URL already carries the query string

    def _record_rate_limit(self, resp: requests.Response) -> None:
        h = resp.headers

        def num(name: str) -> int | None:
            v = h.get(name)
            return int(v) if v and v.isdigit() else None

        if "x-ratelimit-limit" in h:
            self.rate_limit = RateLimit(
                limit=num("x-ratelimit-limit"),
                remaining=num("x-ratelimit-remaining"),
                reset_at=num("x-ratelimit-reset"),
                resource=h.get("x-ratelimit-resource"),
            )

    def _error_for(self, resp: requests.Response) -> errors.APIError:
        try:
            body = resp.json()
        except ValueError:
            body = resp.text
        message = body.get("message", resp.reason) if isinstance(body, dict) else resp.reason
        args = (resp.status_code, message or "", body, resp.url)
        status = resp.status_code

        limited = status == 429 or (
            status == 403
            and (resp.headers.get("x-ratelimit-remaining") == "0" or "rate limit" in (message or "").lower())
        )
        if limited:
            reset = resp.headers.get("x-ratelimit-reset")
            retry = resp.headers.get("retry-after")
            return errors.RateLimited(
                *args,
                reset_at=int(reset) if reset and reset.isdigit() else None,
                retry_after=int(retry) if retry and retry.isdigit() else None,
            )
        cls = {
            401: errors.BadCredentials,
            403: errors.Forbidden,
            404: errors.NotFound,
            422: errors.ValidationFailed,
        }.get(status, errors.APIError)
        return cls(*args)
