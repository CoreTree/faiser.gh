from test_client import API, make

from github_mit import CodeResult, Issue


def test_search_issues_and_text_match_header():
    gh, s = make({("GET", f"{API}/search/issues"): (200, {"total_count": 1, "items": [{"number": 1, "title": "t"}]}, {})})
    [i] = gh.search_issues("is:issue bug", text_match=True, sort="created")
    assert isinstance(i, Issue)
    assert s.calls[0]["params"] == {"per_page": 100, "q": "is:issue bug", "sort": "created"}
    assert s.calls[0]["headers"]["Accept"] == "application/vnd.github.text-match+json"


def test_search_code_paginates():
    nxt = f"{API}/search/code?q=x&page=2"
    item = {"path": "a.py", "url": "u1", "repository": {"full_name": "o/r"}, "text_matches": [{"fragment": "x = 1"}]}
    gh, s = make({
        ("GET", f"{API}/search/code"): (200, {"items": [item]}, {"Link": f'<{nxt}>; rel="next"'}),
        ("GET", nxt): (200, {"items": [{**item, "url": "u2"}]}, {}),
    })
    results = list(gh.search_code("x"))
    assert len(results) == 2 and isinstance(results[0], CodeResult) and results[0] != results[1]
    assert repr(results[0]) == "CodeResult(o/r:a.py)" and results[0].fragments == ["x = 1"]
    assert s.calls[1]["params"] is None


def test_search_count():
    gh, s = make({("GET", f"{API}/search/users"): (200, {"total_count": 42, "items": []}, {})})
    assert gh.search_count("users", "type:org") == 42
    assert s.calls[0]["params"]["per_page"] == 1
