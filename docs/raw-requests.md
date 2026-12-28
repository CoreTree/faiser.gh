# Any endpoint: `request` and `paginate`

The library wraps only a few resources so far, but every REST endpoint is reachable.
These methods use the same auth, headers, error handling and rate-limit tracking as the
wrapped ones.

## `gh.request(method, path, *, params=None, json=None, data=None, headers=None)`

Returns decoded JSON, or `None` when the response has no body (e.g. `204 No Content`).
`data` sends raw bytes instead of JSON; set `Content-Type` in `headers`.

```python
# Read
pr = gh.request("GET", "/repos/python/cpython/pulls/1")
limits = gh.request("GET", "/rate_limit")

# Query parameters
gh.request("GET", "/repos/o/r/commits", params={"sha": "main", "per_page": 5})

# Write
gh.request("POST", "/repos/o/r/releases", json={
    "tag_name": "v1.0.0",
    "name": "v1.0.0",
    "generate_release_notes": True,
})
gh.request("PUT", "/user/starred/python/cpython")       # returns None (204)
gh.request("DELETE", "/repos/o/r/issues/comments/123")
```

`path` can be relative to the base URL (`/repos/...`) or a full URL. That means you can pass
URLs from API responses straight back in:

```python
repo = gh.repo("python/cpython")
langs = gh.request("GET", repo.languages_url)
```

### Custom media types

Some endpoints return other formats when you change the `Accept` header:

```python
diff = gh.request_raw("GET", "/repos/o/r/pulls/1",
                      headers={"Accept": "application/vnd.github.diff"}).text
```

## `gh.request_raw(method, path, **kwargs)`

Same arguments as `request`, but returns the `requests.Response` instead of decoded JSON.
Use it for non-JSON bodies or when you need response headers:

```python
resp = gh.request_raw("GET", "/repos/o/r/contents/README.md",
                      headers={"Accept": "application/vnd.github.raw+json"})
print(resp.text)
print(resp.headers["etag"])
```

Errors are still raised as typed exceptions.

## Wrapping results in models

```python
from github_mit import Repository

data = gh.request("POST", "/user/repos", json={"name": "scratch", "private": True})
repo = Repository(gh.requester, data)
```

## `gh.paginate(path, *, params=None, item_key=None)`

A generator over every item on every page. It follows GitHub's `Link: rel="next"` header and
asks for 100 items per page unless you pass a different `per_page` in `params`.

```python
for pr in gh.paginate("/repos/python/cpython/pulls", params={"state": "open"}):
    print(pr["number"], pr["title"])
```

Some endpoints wrap the list in an object. Give `item_key` to pick the list out:

```python
for run in gh.paginate("/repos/o/r/actions/runs", item_key="workflow_runs"):
    print(run["id"], run["conclusion"])

for hit in gh.paginate("/search/code", params={"q": "TODO repo:o/r"}, item_key="items"):
    print(hit["path"])
```

| Endpoint family | `item_key` |
| --- | --- |
| Most list endpoints (`/repos/{o}/{r}/pulls`, `/user/repos`, …) | none |
| `/search/*` | `"items"` |
| `/repos/{o}/{r}/actions/runs` | `"workflow_runs"` |
| `/repos/{o}/{r}/actions/workflows` | `"workflows"` |
| `/repos/{o}/{r}/actions/artifacts` | `"artifacts"` |
| `/user/installations`, `/installation/repositories` | `"installations"` / `"repositories"` |

Like the model list methods, `paginate` is lazy, so stop iterating and no more pages are fetched.
