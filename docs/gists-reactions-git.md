# Gists, reactions and the Git database

## Gists

Wraps [Gists](https://docs.github.com/en/rest/gists).

```python
g = gh.create_gist({"hello.py": "print('hi')\n"}, description="Demo", public=False)
g = gh.gist(g.id)
g.contents                                  # {"hello.py": "print('hi')\n"}
g.edit(description="Demo v2", files={"hello.py": "print('hello')\n", "old.txt": None})  # None deletes
g.rename_file("hello.py", "main.py")

for rev in g.history():
    print(rev["version"], rev["committed_at"])
g.revision(rev["version"]).contents

g.star(); g.is_starred(); g.unstar()
g.comment("Nice"); g.comments()
g.fork(); g.forks(); g.delete()

gh.gists(); gh.starred_gists(); gh.public_gists(); gh.user("octocat").gists()
```

Gist listings leave out file contents. `gh.gist(id)` includes them, truncated past 1 MB
(the full file is at `raw["files"][name]["raw_url"]`).

## Reactions

Wraps [Reactions](https://docs.github.com/en/rest/reactions). It works on issues, pull
requests, issue comments, review comments, commit comments and releases.

```python
issue.reactions.add("rocket")         # +1, -1, laugh, confused, heart, hooray, rocket, eyes
for r in issue.reactions:
    print(r["user"]["login"], r["content"])
issue.reactions.counts()              # {"+1": 3, "heart": 1, ...}
issue.reactions.delete(reaction_id)

gh.reactions(comment).add("+1")       # any model with an API url…
gh.reactions("https://api.github.com/repos/o/r/releases/1").list(content="hooray")   # …or the url
```

Fetched issues and comments already carry totals in `raw["reactions"]`, so reading them costs no extra request.

## Git database

Wraps the [Git database](https://docs.github.com/en/rest/git), reached through `repo.git`.

```python
git = repo.git

git.ref("heads/main")                 # {"ref", "object": {"sha", "type"}}
list(git.refs("tags/v1."))            # matching refs
git.create_branch("feature", sha)     # or git.create_ref("refs/heads/feature", sha)
git.update_ref("heads/feature", new_sha, force=True)
git.delete_ref("heads/feature")

# Several files in one commit, without a clone:
git.commit_files("main", "Update docs", {
    "docs/a.md": "# A\n",
    "logo.png": open("logo.png", "rb").read(),
    "docs/old.md": None,              # delete
})

# The individual steps:
blob = git.create_blob(b"...")
tree = git.create_tree([{"path": "a.txt", "mode": "100644", "type": "blob", "sha": blob}], base_tree=base)
commit = git.create_commit("msg", tree, parents=[head])
git.update_ref("heads/main", commit)

git.tree("main", recursive=True)["tree"]   # every path in the repo
git.blob(sha); git.commit(sha)
git.create_tag("v1.0", "Release 1.0", commit)    # annotated tag object + refs/tags/v1.0
```
