import pytest
from test_client import API, make

from github_mit import Repository

R = f"{API}/repos/o/r"


def repo(gh):
    return Repository(gh.requester, {"full_name": "o/r"})


def test_deployment_and_status():
    d = {"id": 4, "ref": "main", "environment": "staging", "url": f"{R}/deployments/4",
         "statuses_url": f"{R}/deployments/4/statuses"}
    gh, s = make({
        ("POST", f"{R}/deployments"): (201, d, {}),
        ("POST", d["statuses_url"]): (201, {"state": "success"}, {}),
    })
    dep = repo(gh).create_deployment("main", "staging", auto_merge=False)
    assert s.calls[0]["json"] == {"ref": "main", "environment": "staging", "auto_merge": False}
    dep.create_status("success", environment_url="https://staging.example")
    assert s.calls[1]["json"] == {"state": "success", "environment_url": "https://staging.example"}


def test_pages_info_none_when_disabled_and_enable_payload():
    gh, s = make({
        ("GET", f"{R}/pages"): (404, {"message": "Not Found"}, {}),
        ("POST", f"{R}/pages"): (201, {"html_url": "https://o.github.io/r"}, {}),
    })
    assert repo(gh).pages.info() is None
    repo(gh).pages.enable(branch="gh-pages")
    assert s.calls[1]["json"] == {"source": {"branch": "gh-pages", "path": "/"}}


def test_packages_paths_and_type_check():
    gh, s = make({("GET", f"{API}/orgs/acme/packages"): (200, [{"id": 1, "name": "img", "package_type": "container"}], {})})
    [p] = gh.packages("container", org="acme")
    assert s.calls[0]["params"]["package_type"] == "container" and repr(p) == "Package(container:'img')"
    with pytest.raises(ValueError):
        list(gh.packages("pypi"))


def test_alerts_and_dismiss():
    a = {"number": 3, "state": "open", "url": f"{R}/dependabot/alerts/3"}
    gh, s = make({
        ("GET", f"{R}/dependabot/alerts"): (200, [a], {}),
        ("PATCH", a["url"]): (200, {**a, "state": "dismissed"}, {}),
    })
    [alert] = repo(gh).security.dependabot_alerts(severity="high")
    assert repr(alert) == "Alert(dependabot #3 'open')"
    alert.update("dismissed", dismissed_reason="tolerable_risk")
    assert s.calls[1]["json"] == {"state": "dismissed", "dismissed_reason": "tolerable_risk"}
