# Authentication

Pass an auth object as the first argument to `GitHub`. The client asks it for headers
before **every** request, so credentials that expire, such as GitHub App tokens, can
refresh themselves.

| You have | Use |
| --- | --- |
| A personal access token (classic or fine-grained) | `Token("ghp_...")` |
| A token in an environment variable (CI, GitHub Actions) | `Token.from_env()` |
| The GitHub CLI already logged in | `Token.from_gh_cli()` |
| A GitHub App, acting in an installation | `AppInstallation(app_id, private_key, installation_id)` |
| A GitHub App, acting as the app (`/app/...`) | `App(app_id, private_key)` |
| A user who should log in interactively | `Token.from_device_flow(client_id, scopes)` |
| Nothing (public data only) | `GitHub()` or `NoAuth()` |

## Personal access token

```python
from github_mit import GitHub, Token

gh = GitHub(Token("github_pat_..."))
```

Don't hard-code tokens in source files. `repr(Token(...))` prints `Token(****)`, so the
token won't leak into logs or tracebacks through the object.

## From environment variables

```python
gh = GitHub(Token.from_env())                    # GH_TOKEN, then GITHUB_TOKEN
gh = GitHub(Token.from_env("MY_BOT_TOKEN"))      # your own variable name(s), checked in order
```

Raises `AuthError` when none of the variables is set.

In **GitHub Actions**, expose the workflow token:

```yaml
- run: python my_script.py
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

## From the GitHub CLI

If you've run `gh auth login`, reuse that login. Handy for local scripts:

```python
gh = GitHub(Token.from_gh_cli())
gh = GitHub(Token.from_gh_cli(hostname="ghe.example.com"))   # an Enterprise host
gh = GitHub(Token.from_gh_cli(executable="/opt/bin/gh"))     # gh not on PATH
```

This runs `gh auth token --hostname <hostname>` once, when you call it. It raises
`AuthError` if `gh` isn't installed or isn't logged in.

## GitHub App

Install the extra first: `pip install "github-py-mit[app]"`.

```python
from pathlib import Path
from github_mit import GitHub, AppInstallation

auth = AppInstallation(
    app_id=123456,
    private_key=Path("my-app.private-key.pem").read_text(),
    installation_id=7890123,
)
gh = GitHub(auth)
repo = gh.repo("my-org/my-repo")
```

How it works:

1. It signs a JWT (valid for about 9 minutes) with your app's private key.
2. It exchanges the JWT for an **installation token** via
   `POST /app/installations/{id}/access_tokens`.
3. It reuses that token and fetches a new one about a minute before it expires (installation
   tokens last one hour).

Token exchange failures raise `AuthError`.

### Acting as the app

Some endpoints (listing installations, minting tokens) need the app's own JWT. Use `App`:

```python
from github_mit import App, GitHub

app = App(123456, Path("my-app.private-key.pem").read_text())
gh_app = GitHub(app)

gh_app.app()["slug"]
for inst in gh_app.app_installations():
    print(inst.id, inst.account_login)

inst = gh_app.repo_installation("my-org/my-repo")      # or org_installation / user_installation
token = inst.create_token(repositories=["my-repo"], permissions={"contents": "read"})
inst.suspend(); inst.unsuspend()

gh = GitHub(app.installation(inst.id))                 # an AppInstallation sharing the JWT
list(gh.installation_repos())
```

`AppInstallation(...).app_jwt()` still returns a raw JWT if you need one.

## OAuth device flow

For CLIs and scripts where a user logs in with their browser. Turn on **device flow** in
your OAuth App (or GitHub App) settings, then:

```python
from github_mit import GitHub, Token

token = Token.from_device_flow("Iv1.0123456789abcdef", scopes=["repo", "read:org"])
# prints: Open https://github.com/login/device and enter the code ABCD-1234
gh = GitHub(token)
```

Pass `prompt=` to show the code your own way (it receives a `DeviceCode` with `user_code`
and `verification_uri`). For Enterprise Server pass `host="https://ghe.example.com"`. Polling
follows GitHub's `interval` and `slow_down` instructions. A denied or expired code
raises `AuthError`. GitHub Apps ignore `scopes` because their permissions are set on the app.

## Anonymous

```python
gh = GitHub()      # same as GitHub(NoAuth())
```

Public data only, and 60 requests per hour per IP address.

## GitHub Enterprise Server

Point the client at your server's API root:

```python
gh = GitHub(Token.from_env(), base_url="https://ghe.example.com/api/v3")
```

For a GitHub App on Enterprise Server, pass the same `base_url` to `AppInstallation`
so the token exchange goes to your server:

```python
base = "https://ghe.example.com/api/v3"
gh = GitHub(AppInstallation(app_id, key, installation_id, base_url=base), base_url=base)
```

## Custom auth

Anything with a `headers() -> dict[str, str]` method works:

```python
class VaultToken:
    def headers(self):
        return {"Authorization": f"Bearer {fetch_token_from_vault()}"}

gh = GitHub(VaultToken())
```
