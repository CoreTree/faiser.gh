from test_client import API, make

from github_mit import Repository

R = f"{API}/repos/o/r"


def repo(gh):
    return Repository(gh.requester, {"full_name": "o/r"})


def test_create_edit_fork():
    gh, s = make({
        ("POST", f"{API}/user/repos"): (201, {"full_name": "me/new", "id": 1}, {}),
        ("PATCH", R): (200, {"full_name": "o/renamed", "id": 2}, {}),
        ("POST", f"{R}/forks"): (202, {"full_name": "acme/r", "id": 3}, {}),
    })
    assert gh.create_repo("new", private=True).full_name == "me/new"
    assert s.calls[0]["json"] == {"name": "new", "private": True}
    r = repo(gh)
    assert r.edit(name="renamed").full_name == "o/renamed"
    r = repo(gh)
    r.fork(organization="acme")
    assert s.calls[2]["json"] == {"default_branch_only": False, "organization": "acme"}


def test_collaborators_and_topics():
    gh, s = make({
        ("PUT", f"{R}/collaborators/bob"): (204, None, {}),
        ("GET", f"{R}/collaborators/eve"): (404, {"message": "Not Found"}, {}),
        ("PUT", f"{R}/topics"): (200, {"names": ["a", "b"]}, {}),
    })
    assert repo(gh).add_collaborator("bob", "maintain") is None
    assert not repo(gh).has_collaborator("eve")
    assert repo(gh).set_topics("a", "b") == ["a", "b"]


def test_create_hook_payload():
    gh, s = make({("POST", f"{R}/hooks"): (201, {"id": 1, "url": f"{R}/hooks/1", "config": {"url": "https://x"}}, {})})
    repo(gh).create_hook("https://x", ["push", "pull_request"], secret="shh")
    assert s.calls[0]["json"] == {
        "name": "web", "active": True, "events": ["push", "pull_request"],
        "config": {"url": "https://x", "content_type": "json", "insecure_ssl": "0", "secret": "shh"},
    }
