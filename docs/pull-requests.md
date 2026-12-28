# Pull requests

Wraps [Pulls](https://docs.github.com/en/rest/pulls).

```python
repo = gh.repo("octo/project")

for pr in repo.pulls(state="open", base="main"):   # also head="user:branch", sort, direction
    print(pr.number, pr.title, pr.user.login)

pr = repo.pull(42)
pr = repo.create_pull("Add feature", head="feature-branch", base="main", body="...", draft=True)

pr.edit(title="Better title")
pr.close()

for f in pr.files():                 # dicts: filename, status, additions, deletions, patch
    print(f["filename"])
list(pr.commits())

if not pr.is_merged():
    pr.merge(merge_method="squash", sha=pr.head["sha"])   # sha guards against a moved head
pr.update_branch()                   # merge base into head
```

Issues that are pull requests convert: `issue.as_pull_request()`.

## Reviews

```python
for review in pr.reviews():
    print(review.user.login, review.state)

pr.create_review(event="APPROVE", body="LGTM")
pending = pr.create_review(body="draft", comments=[{"path": "a.py", "line": 3, "body": "nit"}])
pending.submit("REQUEST_CHANGES")
review.dismiss("Stale")

pr.request_reviewers(["octocat"], team_reviewers=["core"])
pr.requested_reviewers()             # {"users": [...], "teams": [...]}
pr.remove_requested_reviewers(["octocat"])
```

## Review comments (comments on the diff)

```python
for c in pr.review_comments():
    print(c.path, c.line, c.body)

c = pr.create_review_comment("Typo", commit_id=pr.head["sha"], path="README.md", line=10)
pr.reply_to_review_comment(c.id, "Fixed")
c.edit("Typo here"); c.delete()

repo.review_comments()               # across every PR in the repo
```
