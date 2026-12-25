"""github_mit: an MIT-licensed client for the GitHub REST API."""

from .actions import Actions, Artifact, Workflow, WorkflowJob, WorkflowRun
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
from .models import Issue, Repository, User

__version__ = "0.1.0"

__all__ = [
    "GitHub",
    "Token",
    "NoAuth",
    "AppInstallation",
    "User",
    "Repository",
    "Issue",
    "Actions",
    "Workflow",
    "WorkflowRun",
    "WorkflowJob",
    "Artifact",
    "GitHubError",
    "AuthError",
    "APIError",
    "BadCredentials",
    "Forbidden",
    "RateLimited",
    "NotFound",
    "ValidationFailed",
]
