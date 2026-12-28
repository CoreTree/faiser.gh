"""Offline tests: a fake session stands in for the network."""

from __future__ import annotations

import json as jsonlib
from typing import Any

import pytest
import requests

from github_mit import GitHub, NotFound, RateLimited, Token
from github_mit.errors import AuthError


class FakeSession(requests.Session):
    def __init__(self, routes: dict[tuple[str, str], tuple[int, Any, dict[str, str]]]):
        super().__init__()
        self.routes = routes
        self.calls: list[dict[str, Any]] = []

    def request(self, method, url, params=None, json=None, headers=None, timeout=None, data=None, **kw):  # type: ignore[override]
        self.calls.append({"method": method, "url": url, "params": params, "json": json, "headers": headers, "data": data})
        status, body, extra = self.routes[(method, url)]
        resp = requests.Response()
        resp.status_code = status
        resp.url = url
        resp._content = jsonlib.dumps(body).encode() if body is not None else b""
        resp.headers.update(extra)
        return resp


API = "https://api.github.com"


def make(routes):
    session = FakeSession(routes)
    return GitHub(Token("t0ken"), session=session), session


def test_headers_and_me():
    gh, s = make({("GET", f"{API}/user"): (200, {"login": "octo", "id": 1}, {})})
    me = gh.me()
    assert me.login == "octo" and repr(me) == "User('octo')"
    h = s.calls[0]["headers"]
    assert h["Authorization"] == "Bearer t0ken"
    assert h["Accept"] == "application/vnd.github+json"
    assert h["X-GitHub-Api-Version"]


def test_unknown_field_raises_attribute_error():
    gh, _ = make({("GET", f"{API}/user"): (200, {"login": "octo"}, {})})
    with pytest.raises(AttributeError):
        gh.me().nope


def test_pagination_follows_link_header():
    page2 = f"{API}/users/octo/repos?per_page=100&page=2"
    gh, s = make({
        ("GET", f"{API}/users/octo"): (200, {"login": "octo"}, {}),
        ("GET", f"{API}/users/octo/repos"): (
            200, [{"full_name": "octo/a"}], {"Link": f'<{page2}>; rel="next"'}
        ),
        ("GET", page2): (200, [{"full_name": "octo/b"}], {}),
    })
    names = [r.full_name for r in gh.user("octo").repos()]
    assert names == ["octo/a", "octo/b"]
    assert s.calls[1]["params"] == {"per_page": 100}
    assert s.calls[2]["params"] is None


def test_not_found():
    gh, _ = make({("GET", f"{API}/repos/x/y"): (404, {"message": "Not Found"}, {})})
    with pytest.raises(NotFound) as ei:
        gh.repo("x/y")
    assert ei.value.status == 404


def test_rate_limited():
    gh, _ = make({("GET", f"{API}/user"): (
        403, {"message": "API rate limit exceeded"},
        {"x-ratelimit-remaining": "0", "x-ratelimit-limit": "60", "x-ratelimit-reset": "1700000000"},
    )})
    with pytest.raises(RateLimited) as ei:
        gh.me()
    assert ei.value.reset_at == 1700000000
    assert gh.rate_limit.remaining == 0


def test_create_issue_posts_body():
    gh, s = make({
        ("GET", f"{API}/repos/o/r"): (200, {"full_name": "o/r"}, {}),
        ("POST", f"{API}/repos/o/r/issues"): (201, {"number": 7, "title": "Bug"}, {}),
    })
    issue = gh.repo("o/r").create_issue("Bug", "details", labels=["bug"])
    assert issue.number == 7
    assert s.calls[1]["json"] == {"title": "Bug", "body": "details", "labels": ["bug"]}


def test_token_from_env(monkeypatch):
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.setenv("GITHUB_TOKEN", "abc")
    assert Token.from_env().headers() == {"Authorization": "Bearer abc"}
    assert "abc" not in repr(Token.from_env())
    monkeypatch.delenv("GITHUB_TOKEN")
    with pytest.raises(AuthError):
        Token.from_env()


def test_enterprise_base_url():
    gh = GitHub(Token("t"), base_url="https://ghe.example/api/v3/", session=FakeSession(
        {("GET", "https://ghe.example/api/v3/user"): (200, {"login": "e"}, {})}
    ))
    assert gh.me().login == "e"


def test_secondary_rate_limit_retry_after():
    gh, _ = make({("POST", f"{API}/repos/o/r/issues"): (
        403, {"message": "You have exceeded a secondary rate limit."}, {"retry-after": "60"},
    )})
    from github_mit import Repository
    repo = Repository(gh.requester, {"full_name": "o/r"})
    with pytest.raises(RateLimited) as ei:
        repo.create_issue("x")
    assert ei.value.retry_after == 60 and ei.value.reset_at is None


def test_request_raw_returns_response():
    gh, _ = make({("GET", f"{API}/rate_limit"): (200, {"rate": {}}, {"etag": "abc"})})
    resp = gh.request_raw("GET", "/rate_limit")
    assert resp.headers["etag"] == "abc"
