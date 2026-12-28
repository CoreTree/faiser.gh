from test_client import API, make

from github_mit import Repository

PR = f"{API}/repos/o/r/pulls/5"


def repo(gh):
    return Repository(gh.requester, {"full_name": "o/r"})


def test_list_and_create_pulls():
    gh, s = make({
        ("GET", f"{API}/repos/o/r/pulls"): (200, [{"number": 5, "title": "Fix", "url": PR}], {}),
        ("POST", f"{API}/repos/o/r/pulls"): (201, {"number": 6, "title": "New", "url": PR}, {}),
    })
    r = repo(gh)
    assert [p.number for p in r.pulls(base="main")] == [5]
    assert s.calls[0]["params"] == {"per_page": 100, "state": "open", "base": "main"}
    pr = r.create_pull("New", "feature", "main", "body", draft=True)
    assert repr(pr) == "PullRequest(#6 'New')"
    assert s.calls[1]["json"] == {"title": "New", "head": "feature", "base": "main", "draft": True, "body": "body"}


def test_merge_and_is_merged():
    gh, s = make({
        ("GET", PR): (200, {"number": 5, "title": "Fix", "url": PR}, {}),
        ("GET", f"{PR}/merge"): (404, {"message": "Not Found"}, {}),
        ("PUT", f"{PR}/merge"): (200, {"merged": True, "sha": "abc"}, {}),
    })
    pr = repo(gh).pull(5)
    assert pr.is_merged() is False
    assert pr.merge(merge_method="squash", sha="def")["merged"]
    assert s.calls[-1]["json"] == {"merge_method": "squash", "sha": "def"}


def test_reviews():
    gh, s = make({
        ("POST", f"{PR}/reviews"): (200, {"id": 9, "state": "PENDING"}, {}),
        ("POST", f"{PR}/reviews/9/events"): (200, {"id": 9, "state": "APPROVED"}, {}),
        ("POST", f"{PR}/requested_reviewers"): (201, {"number": 5, "url": PR}, {}),
    })
    from github_mit import PullRequest

    pr = PullRequest(gh.requester, {"number": 5, "title": "Fix", "url": PR})
    review = pr.create_review(body="looks good")
    assert s.calls[0]["json"] == {"body": "looks good"}
    assert review.submit("APPROVE").state == "APPROVED"
    pr.request_reviewers(["octo"])
    assert s.calls[2]["json"] == {"reviewers": ["octo"], "team_reviewers": []}


def test_issue_as_pull_request():
    gh, _ = make({("GET", PR): (200, {"number": 5, "title": "Fix", "url": PR}, {})})
    from github_mit import Issue

    issue = Issue(gh.requester, {"number": 5, "title": "Fix", "pull_request": {"url": PR}})
    assert issue.as_pull_request().number == 5
