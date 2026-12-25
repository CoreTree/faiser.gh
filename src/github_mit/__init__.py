"""github_mit: an MIT-licensed client for the GitHub REST API."""

from .auth import AppInstallation, NoAuth, Token
from .client import GitHub
from .deployments import Deployment, Environment, Pages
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
from .packages import Package, PackageVersion
from .security import Alert, Security

__version__ = "0.1.0"

__all__ = [
    "GitHub",
    "Token",
    "NoAuth",
    "AppInstallation",
    "User",
    "Repository",
    "Issue",
    "Deployment",
    "Environment",
    "Pages",
    "Package",
    "PackageVersion",
    "Security",
    "Alert",
    "GitHubError",
    "AuthError",
    "APIError",
    "BadCredentials",
    "Forbidden",
    "RateLimited",
    "NotFound",
    "ValidationFailed",
]
