from test_client import API, make

from github_mit import Issue, Repository

R = f"{API}/repos/o/r"


def test_label_crud_quotes_names():
    gh, s = make({
        ("GET", f"{R}/labels/good%20first%20issue"): (200, {"name": "good first issue", "url": f"{R}/labels/x"}, {}),
        ("POST", f"{R}/labels"): (201, {"name": "bug", "color": "f00"}, {}),
    })
    repo = Repository(gh.requester, {"full_name": "o/r"})
    assert repo.label("good first issue").name == "good first issue"
    repo.create_label("bug", "#f00")
    assert s.calls[1]["json"] == {"name": "bug", "color": "f00"}


def test_issue_labels_update_raw():
    gh, s = make({
        ("POST", f"{R}/issues/1/labels"): (200, [{"name": "a"}, {"name": "b"}], {}),
        ("DELETE", f"{R}/issues/1/labels/a%2Fb"): (200, [{"name": "b"}], {}),
    })
    issue = Issue(gh.requester, {"number": 1, "title": "t", "url": f"{R}/issues/1", "labels": [], "milestone": None})
    assert [l.name for l in issue.add_labels("a", "b")] == ["a", "b"]
    assert s.calls[0]["json"] == {"labels": ["a", "b"]}
    issue.remove_label("a/b")
    assert [l.name for l in issue.labels()] == ["b"]
    assert issue.milestone is None


def test_milestones():
    gh, s = make({
        ("GET", f"{R}/milestones"): (200, [{"number": 1, "title": "v1", "url": f"{R}/milestones/1"}], {}),
        ("PATCH", f"{R}/milestones/1"): (200, {"number": 1, "title": "v1", "state": "closed"}, {}),
    })
    repo = Repository(gh.requester, {"full_name": "o/r"})
    [m] = repo.milestones(state="all")
    assert s.calls[0]["params"]["state"] == "all"
    assert m.close().state == "closed"
