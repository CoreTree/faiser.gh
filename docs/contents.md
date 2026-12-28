# Repository contents

Wraps [Repository contents](https://docs.github.com/en/rest/repos/contents).

```python
repo = gh.repo("octo/project")

f = repo.file("setup.cfg", ref="main")      # ref: branch, tag or SHA; default branch if omitted
f.text, f.decoded, f.sha

for entry in repo.contents("src"):          # a directory returns a list of Content
    print(entry.type, entry.path)
    if entry.is_file:
        print(entry.fetch().text)           # listings carry no bytes; fetch() gets them

repo.readme().text
repo.raw_file("big.bin")                    # bytes, up to 100 MB (the JSON form stops at 1 MB)
repo.archive("zipball", ref="v1.0")         # whole repo as bytes
```

## Writing

Each write is one commit.

```python
repo.put_file("notes.md", "Add notes", "# Notes\n", branch="main")          # create
repo.put_file("notes.md", "Update notes", b"...", sha=f.sha)                 # update: pass the current sha
repo.delete_file("notes.md", "Remove notes", sha=f.sha)
```

`content` may be `str` (encoded UTF-8) or `bytes`. Pass `committer={"name": ..., "email": ...}`
to set the committer.
