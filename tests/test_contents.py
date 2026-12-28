import base64

import pytest
from test_client import API, make

from github_mit import Repository

C = f"{API}/repos/o/r/contents"


def repo(gh):
    return Repository(gh.requester, {"full_name": "o/r"})


def test_file_and_dir():
    gh, s = make({
        ("GET", f"{C}/a.txt"): (200, {"type": "file", "path": "a.txt", "encoding": "base64",
                                      "content": base64.b64encode(b"hi\n").decode()}, {}),
        ("GET", f"{C}/"): (200, [{"type": "dir", "path": "src", "url": f"{C}/src"}], {}),
    })
    f = repo(gh).file("a.txt", ref="main")
    assert f.text == "hi\n" and s.calls[0]["params"] == {"ref": "main"}
    [d] = repo(gh).contents()
    assert d.is_dir
    with pytest.raises(ValueError):
        d.decoded


def test_put_and_delete_file():
    gh, s = make({
        ("PUT", f"{C}/a.txt"): (200, {"content": {}, "commit": {"sha": "c1"}}, {}),
        ("DELETE", f"{C}/a.txt"): (200, {"commit": {"sha": "c2"}}, {}),
    })
    assert repo(gh).put_file("a.txt", "msg", "hé", sha="old", branch="dev")["commit"]["sha"] == "c1"
    assert s.calls[0]["json"] == {"message": "msg", "content": base64.b64encode("hé".encode()).decode(),
                                  "sha": "old", "branch": "dev"}
    repo(gh).delete_file("a.txt", "rm", sha="s")
    assert s.calls[1]["json"] == {"message": "rm", "sha": "s"}


def test_archive_rejects_bad_format():
    gh, _ = make({})
    with pytest.raises(ValueError):
        repo(gh).archive("rar")
