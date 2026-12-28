# API reference

Everything listed here is importable from `github_mit`.

## `GitHub`

```python
GitHub(auth=None, *, base_url="https://api.github.com", api_version="2026-03-10",
       timeout=30.0, session=None)
```

| Parameter | Description |
| --- | --- |
| `auth` | An auth object (`Token`, `AppInstallation`, `NoAuth`, or anything with `headers()`). Omit for anonymous. |
| `base_url` | API root. Use `https://HOST/api/v3` for Enterprise Server. A trailing slash is fine. |
| `api_version` | Value of the `X-GitHub-Api-Version` header. `None` leaves the header out. |
| `timeout` | Per-request timeout in seconds. |
| `session` | A `requests.Session` to use (retries, proxies, TLS). One is created if omitted. |

| Method / property | Returns | Description |
| --- | --- | --- |
| `me()` | `User` | The authenticated user (`GET /user`). |
| `user(login)` | `User` | `GET /users/{login}` |
| `repo(full_name)` | `Repository` | `GET /repos/{owner}/{name}`; `full_name` is `"owner/name"`. |
| `search_repos(query, **params)` | iterator of `Repository` | `GET /search/repositories`, all pages. |
| `request(method, path, *, params=None, json=None, data=None, headers=None)` | decoded JSON or `None` | Any endpoint. `path` may be relative or a full URL. |
| `request_raw(method, path, ...)` | `requests.Response` | Same as `request`, but returns the raw response. |
| `paginate(path, *, params=None, item_key=None)` | iterator | Every item across pages; `item_key` unwraps object-wrapped lists. |
| `rate_limit` | `RateLimit` | Rate-limit state from the most recent response. |
| `requester` | `Requester` | The transport; pass it to model constructors. |
| `close()` | | Close the HTTP session. Also called by `with GitHub(...) as gh:`. |

## Auth

### `Token(token)`

Bearer token. Raises `AuthError` if `token` is empty. `repr()` masks the value.

- `Token.from_env(*names)`: the first non-empty variable among `names`, defaulting to
  `GH_TOKEN`, `GITHUB_TOKEN`. Raises `AuthError` if none is set.
- `Token.from_gh_cli(hostname="github.com", executable="gh")`: runs `gh auth token`.
  Raises `AuthError` on failure.

### `AppInstallation(app_id, private_key, installation_id, base_url="https://api.github.com")`

GitHub App installation auth. It caches the installation token and refreshes it about 60
seconds before expiry. Needs the `app` extra.

- `app_jwt() -> str`: a freshly signed app JWT (RS256, about 9 minutes).

### `NoAuth()`

Sends no credentials.

## Models

All models subclass `Resource`:

- Constructor: `Model(requester, data: dict)`
- `.raw`: the JSON dict
- Attribute access to any key in `.raw`; a missing key raises `AttributeError`
- `==` and `hash()` use the `id` field

### `User`

| Member | Description |
| --- | --- |
| `repos(**params)` | Iterator of `Repository` (`GET /users/{login}/repos`). |

### `Repository`

| Member | Description |
| --- | --- |
| `owner` | `User` |
| `issues(state="open", **params)` | Iterator of `Issue`, **including pull requests**. |
| `issue(number)` | `Issue` |
| `create_issue(title, body=None, **fields)` | `Issue`; `fields` are passed through (`labels`, `assignees`, `milestone`, …). |

### `Issue`

| Member | Description |
| --- | --- |
| `user` | Author, as `User`. |
| `is_pull_request` | `True` if this item is a pull request. |
| `comment(body)` | Posts a comment and returns it as an `IssueComment`. |
| `edit(**fields)` | `PATCH`es the issue, updates `.raw` in place and returns `self`. |

## `RateLimit`

Dataclass with `limit`, `remaining`, `reset_at` (Unix time) and `resource` (bucket name). Any
of them may be `None` before the first response.

## Exceptions

| Class | Raised when | Extra attributes |
| --- | --- | --- |
| `GitHubError` | Base class | |
| `AuthError` | Credentials can't be obtained | |
| `APIError` | Any status ≥ 400 | `status`, `message`, `body`, `url` |
| `BadCredentials` | 401 | |
| `Forbidden` | 403 | |
| `RateLimited` | 403/429 caused by a rate limit | `reset_at`, `retry_after` |
| `NotFound` | 404 | |
| `ValidationFailed` | 422 | |

Network failures surface as `requests.RequestException` subclasses.
