from test_client import API, make

O = f"{API}/orgs/acme"


def test_org_repos_members_and_has_member():
    gh, s = make({
        ("GET", O): (200, {"login": "acme", "id": 1}, {}),
        ("GET", f"{O}/repos"): (200, [{"full_name": "acme/a"}], {}),
        ("GET", f"{O}/members/bob"): (204, None, {}),
        ("GET", f"{O}/members/eve"): (404, {"message": "Not Found"}, {}),
    })
    org = gh.org("acme")
    assert [r.full_name for r in org.repos(type="public")] == ["acme/a"]
    assert s.calls[1]["params"]["type"] == "public"
    assert org.has_member("bob") and not org.has_member("eve")


def test_team_membership_and_repo_access():
    gh, s = make({
        ("GET", f"{O}/teams/core"): (200, {"slug": "core", "id": 5}, {}),
        ("PUT", f"{O}/teams/core/memberships/bob"): (200, {"state": "active", "role": "maintainer"}, {}),
        ("PUT", f"{O}/teams/core/repos/acme/a"): (204, None, {}),
    })
    from github_mit import Organization
    team = Organization(gh.requester, {"login": "acme"}).team("core")
    assert repr(team) == "Team(acme/core)"
    assert team.add_member("bob", "maintainer")["role"] == "maintainer"
    team.add_repo("acme/a", "maintain")
    assert s.calls[2]["json"] == {"permission": "maintain"}


def test_team_org_inferred_from_payload():
    gh, _ = make({})
    from github_mit import Team
    t = Team(gh.requester, {"slug": "x", "organization": {"login": "acme"}})
    assert t._path == "/orgs/acme/teams/x"
