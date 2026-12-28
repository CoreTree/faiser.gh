from test_client import API, make

from github_mit import Repository

R = f"{API}/repos/o/r"


def repo(gh):
    return Repository(gh.requester, {"full_name": "o/r"})


def test_check_runs_and_complete():
    run = {"id": 1, "name": "lint", "url": f"{R}/check-runs/1", "status": "in_progress"}
    gh, s = make({
        ("GET", f"{R}/commits/main/check-runs"): (200, {"total_count": 1, "check_runs": [run]}, {}),
        ("PATCH", run["url"]): (200, {**run, "status": "completed", "conclusion": "success"}, {}),
    })
    [cr] = repo(gh).check_runs("main", filter="all")
    assert s.calls[0]["params"] == {"per_page": 100, "filter": "all"}
    cr.complete("success", summary="All good")
    assert s.calls[1]["json"] == {"status": "completed", "conclusion": "success",
                                  "output": {"title": "lint", "summary": "All good"}}
    assert cr.conclusion == "success"


def test_statuses():
    gh, s = make({
        ("POST", f"{R}/statuses/abc"): (201, {"state": "pending"}, {}),
        ("GET", f"{R}/commits/abc/status"): (200, {"state": "success", "total_count": 2, "sha": "abc",
                                                  "statuses": [{"context": "ci", "state": "success"},
                                                               {"context": "lint", "state": "success"}]}, {}),
    })
    repo(gh).create_status("abc", "pending", "ci", target_url="https://ci")
    assert s.calls[0]["json"] == {"state": "pending", "context": "ci", "target_url": "https://ci"}
    combined = repo(gh).combined_status("abc")
    assert combined.state == "success" and combined.by_context == {"ci": "success", "lint": "success"}
