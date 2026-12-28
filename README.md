# fraiser.gh

An MIT-licensed Python client for the GitHub REST API.

This is a custom implementation of a GitHub library written with an MIT License in mind. I didn't want to do this, but I also didn't want to use the GPL or LGPL licenses the library [PyGitHub](https://github.com/PyGithub/PyGithub) pushes.

> **Clean-room note for contributors:** to keep this library MIT, write code from
> [GitHub's REST API docs](https://docs.github.com/en/rest), not from PyGithub's source.
> Please don't copy or port code from LGPL/GPL projects.

**Full documentation: [docs/](docs/README.md)**

## Install from pip

```sh
pip install faiser-gh
```

## Install from clone

```sh
pip install -e ".[dev]"     # from a checkout
pip install -e ".[app]"     # adds GitHub App (JWT) support
pip install -e ".[actions]" # adds setting Actions secrets (PyNaCl)
```

## Usage

```python
from faiser_gh import GitHub, Token

gh = GitHub(Token.from_env())          # GH_TOKEN or GITHUB_TOKEN
# gh = GitHub(Token.from_gh_cli())     # reuse `gh auth login`
# gh = GitHub(Token("ghp_..."))        # explicit PAT
# gh = GitHub()                        # anonymous, 60 req/hour

me = gh.me()
repo = gh.repo("python/cpython")
print(repo.stargazers_count, repo.owner.login)   # any JSON field works as an attribute

for issue in repo.issues(state="open"):          # pagination is automatic
    if not issue.is_pull_request:
        print(issue.number, issue.title)

# Anything not wrapped yet:
gh.request("GET", "/rate_limit")
for run in gh.paginate("/repos/o/r/actions/runs", item_key="workflow_runs"):
    ...
```

GitHub App installation:

```python
from faiser_gh import GitHub, AppInstallation
gh = GitHub(AppInstallation(app_id=123, private_key=pem, installation_id=456))
```

GitHub Enterprise Server: `GitHub(auth, base_url="https://HOST/api/v3")`.

Errors are typed: `NotFound`, `BadCredentials`, `Forbidden`, `RateLimited` (has `.reset_at`),
`ValidationFailed`, all subclasses of `APIError` → `GitHubError`.

## Development

```sh
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
```
