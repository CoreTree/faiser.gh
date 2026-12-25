"""github_mit: an MIT-licensed client for the GitHub REST API."""

from .apps import Installation
from .auth import App, AppInstallation, DeviceCode, NoAuth, Token, device_flow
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
from .models import Issue, Repository, User

__version__ = "0.1.0"

__all__ = [
    "GitHub",
    "Token",
    "NoAuth",
    "AppInstallation",
    "App",
    "Installation",
    "DeviceCode",
    "device_flow",
    "User",
    "Repository",
    "Issue",
    "GitHubError",
    "AuthError",
    "APIError",
    "BadCredentials",
    "Forbidden",
    "RateLimited",
    "NotFound",
    "ValidationFailed",
]
