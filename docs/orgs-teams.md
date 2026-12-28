# Organizations and teams

Wraps [Organizations](https://docs.github.com/en/rest/orgs) and [Teams](https://docs.github.com/en/rest/teams).

## Organizations

```python
org = gh.org("acme")
org.name, org.public_repos, org.raw["plan"]

for o in gh.orgs():                         # orgs you belong to (read:org for private ones)
    print(o.login)
gh.user("octocat").orgs()                   # someone else's public memberships

for repo in org.repos(type="private", sort="pushed"):
    print(repo.full_name)
org.create_repo("new-service", private=True, auto_init=True)

for m in org.members(role="admin"):
    print(m.login)
org.has_member("octocat")                   # True/False (non-members only see public members)
org.membership("octocat")                   # {"state": "active", "role": "member", ...}
org.set_membership("newhire", role="member")    # invites if not a member
org.remove_member("leaver")
org.outside_collaborators(); org.invitations(); org.public_members()
```

## Teams

```python
for team in org.teams():
    print(team.slug, team.name, team.privacy)

core = org.team("core")
team = org.create_team("platform", privacy="closed", description="...")

core.members(role="maintainer")
core.add_member("octocat", role="maintainer")
core.remove_member("octocat")

core.repos()
core.add_repo("acme/api", permission="maintain")    # pull, triage, push, maintain, admin
core.remove_repo("acme/api")
core.child_teams()
core.edit(description="Core maintainers"); core.delete()

gh.my_teams()                               # your teams across all orgs
```
