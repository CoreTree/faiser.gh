# Getting started

## Install

Requires Python 3.10 or newer.

```sh
pip install github-py-mit            # core (depends only on requests)
pip install "github-py-mit[app]"     # + GitHub App authentication (pyjwt)
```

From a checkout of this repository:

```sh
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

The distribution is named `github-py-mit`; the import name is `github_mit`.

## Your first request

You don't need credentials for public data:

```python
from github_mit import GitHub

gh = GitHub()
repo = gh.repo("python/cpython")
print(repo.description)
print(repo.owner.login)       # "python"
```

Anonymous clients get only 60 requests per hour. For real work, authenticate (see
[Authentication](authentication.md)):

```python
from github_mit import GitHub, Token

gh = GitHub(Token.from_env())   # reads GH_TOKEN, then GITHUB_TOKEN
me = gh.me()
print(f"Signed in as {me.login}")
```

## How the library is organised

- **`GitHub`** is the client. You create one and reuse it. It holds a `requests.Session`,
  so connections are pooled. Use it as a context manager or call `close()` when you're done.
- **Auth objects** (`Token`, `AppInstallation`, `NoAuth`) supply the `Authorization` header.
- **Model objects** (`User`, `Repository`, `Issue`) wrap the JSON GitHub returns. Every
  JSON field can be read as an attribute, and the full payload is in `.raw`.
- **Escape hatches**: `gh.request(...)` and `gh.paginate(...)` reach any REST endpoint,
  wrapped or not.
- **Exceptions**: every error is a subclass of `GitHubError`, and HTTP failures map to
  specific classes such as `NotFound` and `RateLimited`.

## Client options

```python
gh = GitHub(
    auth,                                  # optional; anonymous if omitted
    base_url="https://api.github.com",     # change for GitHub Enterprise Server
    api_version="2026-03-10",              # sent as X-GitHub-Api-Version; None to omit
    timeout=30.0,                          # seconds, per request
    session=None,                          # bring your own requests.Session
)
```

Passing your own `session` is how you add retries, proxies or custom TLS settings:

```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

session = requests.Session()
session.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1,
                                                       status_forcelist=[502, 503, 504])))
gh = GitHub(Token.from_env(), session=session)
```

Next: [Authentication](authentication.md).
