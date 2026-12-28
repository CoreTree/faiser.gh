from test_client import API, make

from github_mit import Issue, IssueComment, IssueEvent

I = f"{API}/repos/o/r/issues/3"


def issue(gh):
    return Issue(gh.requester, {"number": 3, "title": "t", "url": I})


def test_comment_returns_model_and_edit():
    c = {"id": 11, "body": "hi", "url": f"{API}/repos/o/r/issues/comments/11", "issue_url": I}
    gh, s = make({
        ("POST", f"{I}/comments"): (201, c, {}),
        ("PATCH", c["url"]): (200, {**c, "body": "edited"}, {}),
    })
    comment = issue(gh).comment("hi")
    assert isinstance(comment, IssueComment) and comment.issue_number == 3
    assert comment.edit("edited").body == "edited"


def test_timeline_types():
    gh, _ = make({("GET", f"{I}/timeline"): (200, [
        {"event": "labeled", "actor": None}, {"event": "commented", "id": 1, "body": "x"},
    ], {})})
    items = list(issue(gh).timeline())
    assert isinstance(items[0], IssueEvent) and items[0].actor is None
    assert isinstance(items[1], IssueComment)


def test_lock_with_reason():
    gh, s = make({("PUT", f"{I}/lock"): (204, None, {})})
    issue(gh).lock("resolved")
    assert s.calls[0]["json"] == {"lock_reason": "resolved"}
