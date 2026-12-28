# Errors and rate limits

## Exception hierarchy

```
GitHubError                 base for everything this library raises
├── AuthError               couldn't obtain credentials (no env var, gh not logged in, app token exchange failed)
└── APIError                the API answered with status >= 400
    ├── BadCredentials      401: token missing, expired or revoked
    ├── Forbidden           403: authenticated but not allowed
    │   └── RateLimited     403 or 429 caused by a rate limit
    ├── NotFound            404
    └── ValidationFailed    422: request body rejected
```

Statuses without a dedicated class (409, 500, …) raise plain `APIError`.

Every `APIError` has:

| Attribute | Meaning |
| --- | --- |
| `status` | HTTP status code |
| `message` | GitHub's `message` field (or the HTTP reason) |
| `body` | Decoded JSON error body, or raw text |
| `url` | The request URL |

`RateLimited` also has:

- `reset_at`: Unix timestamp when a primary limit resets.
- `retry_after`: seconds to wait, sent with secondary limits.

Either can be `None`.

```python
from github_mit import NotFound, ValidationFailed, APIError

try:
    repo = gh.repo("someone/private-thing")
except NotFound:
    print("doesn't exist, or you can't see it")
```

> GitHub returns **404, not 403**, for private resources you can't access, so they don't
> reveal that they exist. A `NotFound` with a valid token often means "missing permission".

Validation errors explain what was wrong in `body["errors"]`:

```python
try:
    repo.create_issue("")
except ValidationFailed as e:
    for err in e.body.get("errors", []):
        print(err)
```

## Rate limits

After each response, the client records GitHub's rate-limit headers:

```python
gh.me()
rl = gh.rate_limit
rl.limit, rl.remaining, rl.reset_at, rl.resource    # e.g. 5000, 4999, 1798063061, "core"
```

| Credentials | Core limit |
| --- | --- |
| Anonymous | 60 / hour per IP |
| Personal access token | 5,000 / hour |
| GitHub App installation | 5,000+ / hour (scales with the installation) |

Search, GraphQL and other APIs have their own buckets. `rl.resource` tells you which
bucket the last response counted against. For the full picture, call
`gh.rate_limit_status()`, which doesn't count against your limit:

```python
gh.rate_limit_status()["search"]      # {"limit": 30, "remaining": 29, "reset": 1798..., "used": 1}
```

### Waiting out a limit

The library doesn't sleep or retry for you. Here is a simple pattern:

```python
import time
from github_mit import RateLimited

def with_backoff(fn, *args, **kwargs):
    while True:
        try:
            return fn(*args, **kwargs)
        except RateLimited as e:
            if e.retry_after is not None:                  # secondary limit
                wait = e.retry_after
            elif e.reset_at is not None:                   # primary limit
                wait = max(e.reset_at - time.time(), 1)
            else:
                wait = 60
            print(f"rate limited; sleeping {wait:.0f}s")
            time.sleep(wait)

repo = with_backoff(gh.repo, "python/cpython")
```

For a long crawl, slow down before you run out:

```python
for repo in gh.user("big-org").repos():
    if gh.rate_limit.remaining is not None and gh.rate_limit.remaining < 50:
        time.sleep(max(gh.rate_limit.reset_at - time.time(), 0) + 1)
    ...
```

GitHub also has **secondary rate limits** for bursts of requests or too many writes. These
come back as 403 or 429 with a "secondary rate limit" message and raise `RateLimited`,
usually with `retry_after` set. If neither field is set, wait at least a minute, and space
out write requests.

## Network errors

Timeouts and connection failures are **not** wrapped. They surface as `requests`
exceptions (`requests.Timeout`, `requests.ConnectionError`). Catch
`requests.RequestException` alongside `GitHubError`, or add retries with a custom session
(see [Getting started](getting-started.md#client-options)).
