# GitHub Actions

Wraps [GitHub Actions](https://docs.github.com/en/rest/actions), reached through `repo.actions`.

## Workflows

```python
actions = gh.repo("octo/project").actions

for wf in actions.workflows():
    print(wf.id, wf.name, wf.path, wf.state)

ci = actions.workflow("ci.yml")              # by file name or id
ci.dispatch("main", inputs={"level": "debug"})   # needs `on: workflow_dispatch`
ci.disable(); ci.enable()
```

## Runs and jobs

```python
for run in actions.runs(branch="main", status="failure", event="push"):
    print(run.id, run.name, run.head_sha[:7], run.conclusion)

run = actions.run(123456789)
run.refresh().status                         # queued, in_progress, completed…
for job in run.jobs():                       # filter="all" for every attempt
    print(job.name, job.conclusion)
    if job.conclusion == "failure":
        print(job.logs()[-2000:])            # plain-text log

run.rerun(failed_only=True, debug=True)
run.cancel()                                 # cancel(force=True) for stuck runs
run.approve()                                # fork PRs from first-time contributors
run.logs()                                   # zip of every job's log (bytes)
run.delete_logs(); run.delete()
```

## Artifacts

```python
for art in actions.artifacts(name="coverage"):
    print(art.name, art.size_in_bytes, art.expired)
zip_bytes = actions.artifact(42).download()
run.artifacts()
```

## Secrets and variables

```python
actions.set_secret("DEPLOY_TOKEN", "s3cret")     # encrypted client-side with the repo's public key
[s["name"] for s in actions.secrets()]           # values are write-only
actions.delete_secret("DEPLOY_TOKEN")

actions.set_variable("ENVIRONMENT", "prod")      # creates or updates
actions.variable("ENVIRONMENT")                  # "prod"
actions.variables(); actions.delete_variable("ENVIRONMENT")
```

Setting secrets needs PyNaCl: `pip install github-py-mit[actions]`.
Organization and environment secrets are not wrapped yet; use `gh.request`.
