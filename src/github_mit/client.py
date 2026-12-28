from __future__ import annotations

from typing import Any, Iterator

import requests

from ._http import DEFAULT_API_VERSION, DEFAULT_BASE_URL, RateLimit, Requester
from .auth import Auth
from .models import Issue, Repository, User
from .search import CodeResult, CommitResult, search, search_count
from .models import Repository, User
from .orgs import Organization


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

    def create_repo(self, name: str, **fields: Any) -> Repository:
        """A repository for the authenticated user. ``fields``: ``private``, ``description``,
        ``auto_init``, ``gitignore_template``, ``license_template``, ``has_issues``…
        For an organization use ``POST /orgs/{org}/repos``."""
        return Repository(self._r, self._r.json("POST", "/user/repos", json={"name": name, **fields}))
    
    # --- search ----------------------------------------------------------
    # ``params`` are ``sort`` and ``order``; ``text_match=True`` adds matched snippets.
    def org(self, login: str) -> Organization:
        return Organization(self._r, self._r.json("GET", f"/orgs/{login}"))

    def orgs(self) -> Iterator[Organization]:
        """Organizations the authenticated user belongs to (``read:org`` scope for private memberships)."""
        for item in self._r.paginate("/user/orgs"):
            yield Organization(self._r, item)

    def my_teams(self) -> Iterator[Any]:
        """Teams the authenticated user belongs to, across organizations."""
        from .orgs import Team

        for item in self._r.paginate("/user/teams"):
            yield Team(self._r, item)

    def search_repos(self, query: str, **params: Any) -> Iterator[Repository]:
        for item in self._r.paginate("/search/repositories", params={"q": query, **params}, item_key="items"):
            yield Repository(self._r, item)

    def search_code(self, query: str, *, text_match: bool = False, **params: Any) -> Iterator[CodeResult]:
        """Needs authentication. Query must include a term, e.g. ``"Requester repo:octo/x"``."""
        for item in search(self._r, "code", query, text_match=text_match, **params):
            yield CodeResult(self._r, item)

    def search_issues(self, query: str, *, text_match: bool = False, **params: Any) -> Iterator[Issue]:
        """Issues and pull requests. Include ``is:issue`` or ``is:pr`` in the query."""
        for item in search(self._r, "issues", query, text_match=text_match, **params):
            yield Issue(self._r, item)

    def search_users(self, query: str, *, text_match: bool = False, **params: Any) -> Iterator[User]:
        """Users and organizations (``type:org``)."""
        for item in search(self._r, "users", query, text_match=text_match, **params):
            yield User(self._r, item)

    def search_commits(self, query: str, *, text_match: bool = False, **params: Any) -> Iterator[CommitResult]:
        for item in search(self._r, "commits", query, text_match=text_match, **params):
            yield CommitResult(self._r, item)

    def search_topics(self, query: str, **params: Any) -> Iterator[dict[str, Any]]:
        yield from search(self._r, "topics", query, **params)

    def search_count(self, kind: str, query: str) -> int:
        """How many results a query has. ``kind``: repositories, code, issues, users, commits, topics."""
        return search_count(self._r, kind, query)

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
