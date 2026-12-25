# Working with resources

## How model objects behave

`User`, `Repository` and `Issue` wrap the JSON object GitHub returned:

```python
repo = gh.repo("python/cpython")

repo.full_name          # any JSON key is readable as an attribute
repo.stargazers_count
repo.raw                # the complete dict, e.g. repo.raw["license"]["spdx_id"]
repo.does_not_exist     # AttributeError
```

Things to know:

- **Every field works, not just documented ones.** When GitHub adds a field, you can read
  it right away.
- **Objects are snapshots.** Their data is what the API returned when they were fetched.
  Fetch again to refresh (`gh.repo(repo.full_name)`).
- **Nested objects stay dicts** unless a property wraps them (`repo.owner` and
  `issue.user` return `User` objects). Example: `repo.raw["permissions"]["push"]`.
- **Equality uses the GitHub `id`**, so two fetches of the same repo compare equal and
  can go in a `set` or be used as `dict` keys.
- **List methods are lazy generators.** Pages are fetched as you iterate. Wrap them in
  `list()` to fetch everything, or use `itertools.islice` to stop early.

## Users

```python
me = gh.me()                       # the authenticated user (needs auth)
octo = gh.user("octocat")          # anyone

octo.login, octo.id, octo.name, octo.public_repos

for repo in octo.repos():          # public repos, all pages
    print(repo.full_name)

for repo in octo.repos(type="owner", sort="updated"):   # query params are passed through
    ...
```

## Repositories

```python
repo = gh.repo("owner/name")

repo.name, repo.full_name, repo.private, repo.default_branch
repo.owner                         # User
```

### Issues

```python
for issue in repo.issues():                                   # open issues (default)
    ...
for issue in repo.issues(state="closed", labels="bug", sort="updated"):
    ...

issue = repo.issue(42)
```

> **Note:** GitHub's issues endpoint also returns **pull requests**. Filter them with
> `issue.is_pull_request`:
>
> ```python
> real_issues = [i for i in repo.issues() if not i.is_pull_request]
> ```

Creating and changing issues:

```python
issue = repo.create_issue(
    "Crash on startup",
    "Steps to reproduce: ...",
    labels=["bug"],                  # any other field of the create-issue API
    assignees=["octocat"],
)

issue.comment("Thanks, looking into it.")       # returns the new comment as a dict
issue.edit(state="closed", state_reason="completed")   # updates issue.raw in place
issue.user                                      # author, as a User
```

## Search

```python
for repo in gh.search_repos("language:python stars:>10000", sort="stars"):
    print(repo.full_name, repo.stargazers_count)

gh.search_issues("repo:python/cpython is:issue is:open label:type-bug")    # Issue objects
gh.search_users("location:Berlin followers:>500 type:user")                 # User objects
gh.search_code("Requester repo:octo/x language:python")                    # CodeResult (auth required)
gh.search_commits("repo:octo/x author:octocat fix")                        # CommitResult
gh.search_topics("machine-learning is:featured")                           # dicts
gh.search_count("issues", "repo:python/cpython is:pr is:open")             # one cheap request
```

Pass `text_match=True` to get matched snippets (`result.fragments` on code results,
`raw["text_matches"]` on the rest). `sort=` and `order=` work on every search.

The query uses [GitHub's search syntax](https://docs.github.com/en/search-github/searching-on-github).
Each search returns at most 1,000 results and has its own rate limit: 30 requests a minute
(10 for code search) when authenticated.

## Stopping early

Generators fetch lazily, so this reads a single page:

```python
from itertools import islice

first_ten = list(islice(gh.user("torvalds").repos(), 10))
```

## Something not wrapped yet?

Pull requests, releases, Actions and more are reachable now through
[`request` and `paginate`](raw-requests.md).
