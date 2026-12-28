from test_client import API, make

from github_mit import Repository
from github_mit.releases import Release

R = f"{API}/repos/o/r"
REL = {"id": 1, "tag_name": "v1", "url": f"{R}/releases/1",
       "upload_url": "https://uploads.github.com/repos/o/r/releases/1/assets{?name,label}"}


def test_create_and_latest():
    gh, s = make({
        ("POST", f"{R}/releases"): (201, REL, {}),
        ("GET", f"{R}/releases/latest"): (200, REL, {}),
    })
    repo = Repository(gh.requester, {"full_name": "o/r"})
    rel = repo.create_release("v1", "Version 1", generate_release_notes=True)
    assert s.calls[0]["json"] == {"tag_name": "v1", "draft": False, "prerelease": False,
                                  "generate_release_notes": True, "name": "Version 1"}
    assert repo.latest_release() == rel


def test_upload_asset_sends_raw_bytes():
    url = "https://uploads.github.com/repos/o/r/releases/1/assets"
    gh, s = make({("POST", url): (201, {"id": 7, "name": "app.zip", "url": f"{R}/releases/assets/7"}, {})})
    asset = Release(gh.requester, REL).upload_asset("app.zip", b"PK\x03\x04", label="App")
    assert asset.name == "app.zip"
    call = s.calls[0]
    assert call["params"] == {"name": "app.zip", "label": "App"}
    assert call["headers"]["Content-Type"] == "application/zip"
    assert call["data"] == b"PK\x03\x04" and call["json"] is None


def test_download_asset_asks_for_octet_stream():
    from github_mit.releases import ReleaseAsset
    gh, s = make({("GET", f"{R}/releases/assets/7"): (200, "bin", {})})
    ReleaseAsset(gh.requester, {"id": 7, "url": f"{R}/releases/assets/7"}).download()
    assert s.calls[0]["headers"]["Accept"] == "application/octet-stream"
