# github_mit documentation

`github_mit` is an MIT-licensed Python client for the [GitHub REST API](https://docs.github.com/en/rest).

| Guide | What it covers |
| --- | --- |
| [Getting started](getting-started.md) | Install, first request, the shape of the library |
| [Authentication](authentication.md) | Tokens, the `gh` CLI, GitHub Apps, anonymous access, Enterprise Server |
| [Working with resources](resources.md) | Users, repositories, issues, search, and how model objects behave |
| [Deployments, Pages, Packages, security](deployments-pages-packages-security.md) | Deployments and environments; Pages; packages; code-scanning, Dependabot and secret-scanning alerts; advisories |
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
