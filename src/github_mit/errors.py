"""Exceptions raised by github_mit."""

from __future__ import annotations

from typing import Any


class GitHubError(Exception):
    """Base class for every error this library raises."""


class AuthError(GitHubError):
    """Credentials could not be obtained (e.g. `gh` not logged in, no env token)."""


class APIError(GitHubError):
    """The API answered with a non-2xx status."""

    def __init__(self, status: int, message: str, body: Any = None, url: str = ""):
        super().__init__(f"{status} {message}" + (f" ({url})" if url else ""))
        self.status = status
        self.message = message
        self.body = body
        self.url = url


class BadCredentials(APIError):
    """401: the token is missing, expired or revoked."""


class Forbidden(APIError):
    """403: authenticated but not allowed."""


class RateLimited(Forbidden):
    """403/429 because a rate limit was hit.

    `reset_at` is a Unix timestamp (primary limits); `retry_after` is seconds to wait
    (secondary limits). Either may be None.
    """

    def __init__(self, *args: Any, reset_at: int | None = None, retry_after: int | None = None, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.reset_at = reset_at
        self.retry_after = retry_after


class NotFound(APIError):
    """404: missing, or private and invisible to these credentials."""


class ValidationFailed(APIError):
    """422: the request body was rejected."""
