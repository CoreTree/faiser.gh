"""github_mit: an MIT-licensed client for the GitHub REST API."""

from .auth import AppInstallation, NoAuth, Token
from .client import GitHub
from .errors import (
    APIError,
    AuthError,
    BadCredentials,
    Forbidden,
    GitHubError,
    NotFound,
    RateLimited,
    ValidationFailed,
)
from .gists import Gist
from .git import Git
from .models import Issue, Repository, User
from .reactions import Reactions

__version__ = "0.1.0"

__all__ = [
    "GitHub",
    "Token",
    "NoAuth",
    "AppInstallation",
    "User",
    "Repository",
    "Issue",
    "Gist",
    "Git",
    "Reactions",
    "GitHubError",
    "AuthError",
    "APIError",
    "BadCredentials",
    "Forbidden",
    "RateLimited",
    "NotFound",
    "ValidationFailed",
]
