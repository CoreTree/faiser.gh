# Checks and statuses

Wraps [Checks](https://docs.github.com/en/rest/checks) and
[Commit statuses](https://docs.github.com/en/rest/commits/statuses). These are two
systems for reporting CI results on a commit. Statuses are simple and work with any
token. Check runs are richer (annotations, Markdown output) but only GitHub Apps can create them.

## Reading results

```python
for run in repo.check_runs("main"):               # SHA, branch or tag
    print(run.name, run.status, run.conclusion)
repo.check_runs(pr.head["sha"], check_name="tests", filter="all")

for suite in repo.check_suites("main"):
    print(suite.app["slug"], suite.conclusion)
    for run in suite.check_runs():
        ...

combined = repo.combined_status("main")
combined.state                                    # failure, pending, success
combined.by_context                               # {"ci/jenkins": "success", ...}
repo.statuses("main")                             # full history, newest first
```

## Reporting results

```python
# Commit statuses: any token with write access
repo.create_status(sha, "pending", context="ci/build", target_url="https://ci.example/123")
repo.create_status(sha, "success", context="ci/build", description="Built in 2m")

# Check runs: GitHub App auth (see Authentication)
run = repo.create_check_run("lint", head_sha=sha, status="in_progress")
run.update(output={"title": "Lint", "summary": "3 warnings",
                   "annotations": [{"path": "a.py", "start_line": 1, "end_line": 1,
                                    "annotation_level": "warning", "message": "unused import"}]})
run.complete("success", summary="No problems")
run.annotations(); run.rerequest()
```
