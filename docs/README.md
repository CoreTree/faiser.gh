# github_mit documentation

`github_mit` is an MIT-licensed Python client for the [GitHub REST API](https://docs.github.com/en/rest).

| Guide | What it covers |
| --- | --- |
| [Getting started](getting-started.md) | Install, first request, the shape of the library |
| [Authentication](authentication.md) | Tokens, the `gh` CLI, GitHub Apps (as app and installation), OAuth device flow, anonymous access, Enterprise Server |
| [Working with resources](resources.md) | Users, repositories, issues, search, and how model objects behave |
| [Utilities](utilities.md) | Rate-limit buckets, meta, API versions, Markdown, licenses, gitignore templates |
| [Deployments, Pages, Packages, security](deployments-pages-packages-security.md) | Deployments and environments; Pages; packages; code-scanning, Dependabot and secret-scanning alerts; advisories |
| [Gists, reactions and the Git database](gists-reactions-git.md) | Gists; emoji reactions; refs, blobs, trees, commits, multi-file commits |
| [Checks and statuses](checks-statuses.md) | Check runs and suites, commit statuses |
| [Activity](activity.md) | Stars, watching, notifications, event feeds |
| [Repository administration](repo-admin.md) | Create, edit, fork, transfer, delete; collaborators; topics; webhooks; deploy keys |
| [GitHub Actions](actions.md) | Workflows, runs, jobs, logs, artifacts, secrets, variables |
| [Organizations and teams](orgs-teams.md) | Org repos and members, teams, team membership and repo access |
| [Issue comments and events](issue-comments-events.md) | Comments, events, timelines, locking |
| [Labels and milestones](labels-milestones.md) | Managing labels and milestones, labelling issues |
| [Releases](releases.md) | Releases, release notes, uploading and downloading assets |
| [Commits, branches and tags](commits-branches-tags.md) | History, comparing refs, branch protection, merging |
| [Repository contents](contents.md) | Reading, writing and deleting files; README; archives |
| [Pull requests](pull-requests.md) | PRs, merging, reviews, review comments |
| [Any endpoint: `request` and `paginate`](raw-requests.md) | Calling endpoints the library doesn't wrap yet |
| [Errors and rate limits](errors-and-rate-limits.md) | The exception hierarchy, retrying, reading rate-limit state |
| [API reference](api-reference.md) | Every public class, method and parameter |

## Thirty-second tour

```python
from github_mit import GitHub, Token

with GitHub(Token.from_env()) as gh:
    repo = gh.repo("python/cpython")
    print(repo.full_name, repo.stargazers_count)

    for issue in repo.issues(state="open"):
        if not issue.is_pull_request:
            print(f"#{issue.number} {issue.title}")
            break
```
