from test_client import API, make

from github_mit import Repository


def test_rate_limit_status_and_gitignore():
    gh, _ = make({
        ("GET", f"{API}/rate_limit"): (200, {"resources": {"core": {"remaining": 1}}, "rate": {}}, {}),
        ("GET", f"{API}/gitignore/templates/Python"): (200, {"name": "Python", "source": "*.pyc\n"}, {}),
    })
    assert gh.rate_limit_status()["core"]["remaining"] == 1
    assert gh.gitignore_template("Python") == "*.pyc\n"


def test_render_markdown_returns_html_text():
    gh, s = make({("POST", f"{API}/markdown"): (200, "<p>hi</p>", {})})
    assert gh.render_markdown("hi", mode="gfm", context="o/r") == '"<p>hi</p>"'  # FakeSession JSON-encodes bodies
    assert s.calls[0]["json"] == {"text": "hi", "mode": "gfm", "context": "o/r"}


def test_repo_license_none_when_missing():
    gh, _ = make({("GET", f"{API}/repos/o/r/license"): (404, {"message": "Not Found"}, {})})
    assert Repository(gh.requester, {"full_name": "o/r"}).license() is None
