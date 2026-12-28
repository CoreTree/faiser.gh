# Utilities

Small endpoints that don't belong to a resource.

```python
gh.rate_limit_status()                # every bucket; free to call
gh.rate_limit_status()["core"]["remaining"]

gh.meta()["hooks"]                    # IP ranges webhooks come from; also "actions", "git", ssh_key_fingerprints
gh.api_versions()                     # REST API versions the server supports
gh.zen()                              # a line of GitHub zen

gh.render_markdown("Fixes #1, cc @octocat", mode="gfm", context="octo/project")   # HTML string

gh.licenses(featured=True)            # [{"key": "mit", "spdx_id": "MIT", ...}, ...]
gh.license("mit")["body"]             # full text
repo.license()                        # detected license file, or None
repo.community_profile()["health_percentage"]

gh.gitignore_templates()              # ["Actionscript", "Ada", ...]
gh.gitignore_template("Python")       # the text

gh.emojis()["rocket"]                 # image URL
```
