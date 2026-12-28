import base64

import pytest
from test_client import API, make

from github_mit import Issue, Repository

G = f"{API}/repos/o/r/git"


def test_create_and_edit_gist():
    gh, s = make({
        ("POST", f"{API}/gists"): (201, {"id": "g1", "url": f"{API}/gists/g1", "files": {"a.py": {"content": "x"}}}, {}),
        ("PATCH", f"{API}/gists/g1"): (200, {"id": "g1", "files": {}}, {}),
    })
    g = gh.create_gist({"a.py": "x"}, "demo")
    assert s.calls[0]["json"] == {"files": {"a.py": {"content": "x"}}, "public": False, "description": "demo"}
    assert g.contents == {"a.py": "x"}
    g.edit(files={"a.py": None, "b.py": "y"})
    assert s.calls[1]["json"] == {"files": {"a.py": None, "b.py": {"content": "y"}}}


def test_reactions_on_issue_and_by_url():
    url = f"{API}/repos/o/r/issues/1"
    gh, s = make({
        ("POST", f"{url}/reactions"): (201, {"id": 5, "content": "heart"}, {}),
        ("GET", f"{API}/repos/o/r/issues/comments/9/reactions"): (200, [{"content": "+1"}, {"content": "+1"}], {}),
    })
    issue = Issue(gh.requester, {"number": 1, "title": "t", "url": url})
    issue.reactions.add("heart")
    with pytest.raises(ValueError):
        issue.reactions.add("thumbsup")
    counts = gh.reactions(f"{API}/repos/o/r/issues/comments/9").counts()
    assert counts["+1"] == 2 and counts["heart"] == 0


def test_commit_files_builds_blob_tree_commit_ref():
    gh, s = make({
        ("GET", f"{G}/ref/heads/main"): (200, {"object": {"sha": "head"}}, {}),
        ("GET", f"{G}/commits/head"): (200, {"tree": {"sha": "basetree"}}, {}),
        ("POST", f"{G}/blobs"): (201, {"sha": "blob1"}, {}),
        ("POST", f"{G}/trees"): (201, {"sha": "tree2"}, {}),
        ("POST", f"{G}/commits"): (201, {"sha": "commit2"}, {}),
        ("PATCH", f"{G}/refs/heads/main"): (200, {"object": {"sha": "commit2"}}, {}),
    })
    git = Repository(gh.requester, {"full_name": "o/r"}).git
    assert git.commit_files("main", "msg", {"a.txt": "hi", "old.txt": None}) == "commit2"
    blob, tree, commit, ref = (c["json"] for c in s.calls[2:])
    assert base64.b64decode(blob["content"]) == b"hi"
    assert tree == {"base_tree": "basetree", "tree": [
        {"path": "a.txt", "mode": "100644", "type": "blob", "sha": "blob1"},
        {"path": "old.txt", "mode": "100644", "type": "blob", "sha": None}]}
    assert commit == {"message": "msg", "tree": "tree2", "parents": ["head"]}
    assert ref == {"sha": "commit2", "force": False}


def test_create_ref_qualifies_name():
    gh, s = make({("POST", f"{G}/refs"): (201, {"ref": "refs/heads/x"}, {})})
    Repository(gh.requester, {"full_name": "o/r"}).git.create_branch("x", "abc")
    assert s.calls[0]["json"] == {"ref": "refs/heads/x", "sha": "abc"}
