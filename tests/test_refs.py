from test_client import API, make

from github_mit import Repository

R = f"{API}/repos/o/r"


def repo(gh):
    return Repository(gh.requester, {"full_name": "o/r"})


def test_commits_and_compare():
    c = {"sha": "abcdef123", "url": f"{R}/commits/abcdef123", "commit": {"message": "Fix it\n\nbody"}, "author": None}
    gh, s = make({
        ("GET", f"{R}/commits"): (200, [c], {}),
        ("GET", f"{R}/compare/main...dev"): (200, {"status": "ahead", "ahead_by": 1, "behind_by": 0, "commits": [c]}, {}),
    })
    [commit] = repo(gh).commits(path="src")
    assert repr(commit) == "Commit(abcdef1 'Fix it')" and commit.author is None
    assert s.calls[0]["params"] == {"per_page": 100, "path": "src"}
    cmp = repo(gh).compare("main", "dev")
    assert cmp.ahead_by == 1 and cmp.commits[0].sha == "abcdef123"


def test_branches_and_protection():
    gh, s = make({
        ("GET", f"{R}/branches"): (200, [{"name": "main", "commit": {"sha": "s1"}}], {}),
        ("PUT", f"{R}/branches/main/protection"): (200, {"enforce_admins": {"enabled": True}}, {}),
    })
    [b] = repo(gh).branches(protected=True)
    assert s.calls[0]["params"] == {"per_page": 100, "protected": "true"}
    assert b.sha == "s1"
    b.set_protection(enforce_admins=True)
    assert s.calls[1]["json"] == {"required_status_checks": None, "enforce_admins": True,
                                  "required_pull_request_reviews": None, "restrictions": None}


def test_branches_compare_by_repo_and_name():
    gh, _ = make({})
    from github_mit import Branch
    a = Branch(gh.requester, {"name": "main"}, "o/r")
    assert a == Branch(gh.requester, {"name": "main"}, "o/r")
    assert a != Branch(gh.requester, {"name": "main"}, "o/other")


def test_merge_already_merged_returns_none():
    gh, _ = make({("POST", f"{R}/merges"): (204, None, {})})
    assert repo(gh).merge("main", "dev") is None
