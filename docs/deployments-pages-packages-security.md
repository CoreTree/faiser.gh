# Deployments, Pages, Packages and security

## Deployments and environments

Wraps [Deployments](https://docs.github.com/en/rest/deployments).

```python
dep = repo.create_deployment("main", "staging", description="Deploy #42", auto_merge=False)
dep.create_status("in_progress", log_url="https://ci.example/42")
dep.create_status("success", environment_url="https://staging.example.com")

for d in repo.deployments(environment="production"):
    print(d.id, d.ref, d.sha[:7], d.creator and d.creator.login)
    print(next(d.statuses(), {}).get("state"))
repo.deployment(123).delete()                 # mark it "inactive" first

for env in repo.environments():
    print(env.name, env.protection_rules)
repo.set_environment("production", wait_timer=10, reviewers=[{"type": "User", "id": 1}])
repo.delete_environment("old")
```

## GitHub Pages

Wraps [Pages](https://docs.github.com/en/rest/pages), reached through `repo.pages`.

```python
repo.pages.info()                       # settings dict, or None if Pages is off
repo.pages.enable(branch="gh-pages")    # or enable(build_type="workflow") for Actions
repo.pages.update(cname="docs.example.com", https_enforced=True)
repo.pages.latest_build()["status"]
repo.pages.request_build(); repo.pages.builds(); repo.pages.health()
repo.pages.disable()
```

## Packages

Wraps [Packages](https://docs.github.com/en/rest/packages). Listing packages needs a classic
token with `read:packages`. The `package_type` argument is required.

```python
for p in gh.packages("container", org="acme"):     # or user="octocat", or neither for yours
    print(p.name, p.visibility)

pkg = gh.package("container", "api", org="acme")
for v in pkg.versions():
    print(v.name, v.raw["metadata"]["container"]["tags"])
v.delete(); v.restore()
```

## Security alerts

Wraps [Code scanning](https://docs.github.com/en/rest/code-scanning),
[Dependabot alerts](https://docs.github.com/en/rest/dependabot/alerts) and
[Secret scanning](https://docs.github.com/en/rest/secret-scanning), reached through `repo.security`.
Reading alerts needs admin or security-manager access to the repository.

```python
sec = repo.security

for a in sec.dependabot_alerts(state="open", severity="critical"):
    print(a.number, a.security_advisory["summary"], a.dependency["package"]["name"])
    a.update("dismissed", dismissed_reason="tolerable_risk", dismissed_comment="Not reachable")

sec.code_scanning_alerts(state="open", tool_name="CodeQL")
sec.code_scanning_alert(5).update("dismissed", dismissed_reason="false positive")

for a in sec.secret_scanning_alerts(state="open"):
    print(a.secret_type_display_name, list(sec.secret_locations(a.number)))
    a.update("resolved", resolution="revoked")

sec.vulnerability_alerts_enabled()
sec.set_vulnerability_alerts(True)
sec.set_automated_security_fixes(True)
sec.set_private_vulnerability_reporting(True)
sec.advisories(state="published")             # this repo's own advisories
```

The GitHub Advisory Database:

```python
for adv in gh.advisories(ecosystem="pip", affects="requests@2.30.0"):
    print(adv["ghsa_id"], adv["severity"], adv["summary"])
gh.advisory("GHSA-j8r2-6x86-q33q")
```
