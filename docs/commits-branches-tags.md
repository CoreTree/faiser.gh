# Commits, branches and tags

Wraps [Commits](https://docs.github.com/en/rest/commits), [Branches](https://docs.github.com/en/rest/branches)
and [repository tags](https://docs.github.com/en/rest/repos/repos#list-repository-tags).

## Commits

```python
for c in repo.commits(sha="main", path="src/", since="2026-01-01T00:00:00Z"):
    print(c.sha[:7], c.message.splitlines()[0], c.author and c.author.login)

c = repo.commit("v1.0")                 # any ref; .files lists changed files (up to 300)
c.create_comment("Nice", path="a.py", line=3)

cmp = repo.compare("main", "feature")   # or "fork-owner:branch"
cmp.status, cmp.ahead_by, cmp.behind_by, cmp.commits, cmp.files
```

`c.author` is the GitHub account; it is `None` when the commit email matches no account.
The git-level author is `c.commit["author"]`.

## Branches

```python
for b in repo.branches(protected=True):
    print(b.name, b.sha)

b = repo.branch("main")
b.rename("trunk")
b.protection()
b.set_protection(
    required_status_checks={"strict": True, "contexts": ["ci"]},
    enforce_admins=True,
    required_pull_request_reviews={"required_approving_review_count": 1},
    restrictions=None,
)
b.remove_protection()

repo.merge(base="main", head="feature")  # merge commit dict, or None if nothing to merge
```

Branches compare equal by repository and name.

## Tags

```python
for t in repo.tags():
    print(t.name, t.sha)
```

Annotated tag objects and creating refs are in the Git database API (`request()` for now).
