# Repository administration

Wraps the write side of [Repositories](https://docs.github.com/en/rest/repos/repos),
[Collaborators](https://docs.github.com/en/rest/collaborators), topics,
[Webhooks](https://docs.github.com/en/rest/repos/webhooks) and
[Deploy keys](https://docs.github.com/en/rest/deploy-keys).

## Creating, editing, deleting

```python
repo = gh.create_repo("my-tool", private=True, auto_init=True, license_template="mit")

repo.edit(description="A tool", homepage="https://example.com", delete_branch_on_merge=True)
repo.edit(name="better-name")              # rename; .full_name updates
repo.edit(archived=True)
repo.transfer("acme")                      # to a user or org
repo.delete()                              # permanent; needs the delete_repo scope

fork = gh.repo("octo/project").fork(organization="acme", default_branch_only=True)
gh.repo("octo/template").create_from_template("from-template", owner="acme", private=True)
```

Forking is asynchronous: the returned repository can take a few seconds to have contents.

## Information

```python
repo.languages()                           # {"Python": 123456, ...}
repo.contributors()                        # User objects with .contributions
repo.forks(sort="stargazers")
repo.topics(); repo.set_topics("cli", "github")
```

## Collaborators

```python
for u in repo.collaborators(affiliation="outside"):
    print(u.login, u.raw["permissions"])

repo.has_collaborator("octocat")
repo.collaborator_permission("octocat")    # admin, write, read, none
repo.add_collaborator("octocat", "maintain")   # invitation dict, or None if access was updated
repo.remove_collaborator("octocat")
repo.invitations()
```

## Webhooks

```python
hook = repo.create_hook("https://example.com/hook", ["push", "pull_request"], secret="...")
hook.ping()
hook.edit(add_events=["issues"], active=True)
for d in hook.deliveries():
    print(d["id"], d["event"], d["status_code"])
hook.redeliver(d["id"])
hook.delete()
```

## Deploy keys

```python
key = repo.add_deploy_key("ci", open("id_ed25519.pub").read(), read_only=True)
for k in repo.deploy_keys():
    print(k.id, k.title, k.read_only)
key.delete()
```
