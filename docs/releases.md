# Releases

Wraps [Releases](https://docs.github.com/en/rest/releases).

```python
for rel in repo.releases():                 # newest first
    print(rel.tag_name, rel.name, rel.published_at)

rel = repo.latest_release()                 # NotFound if there is none
rel = repo.release_by_tag("v1.2.0")
rel = repo.release(123456)

rel = repo.create_release(
    "v1.3.0", name="1.3.0", draft=True,
    target_commitish="main", generate_release_notes=True,
)
rel.edit(draft=False, make_latest="true")
rel.delete()                                # the git tag is kept

repo.generate_release_notes("v1.3.0", previous_tag_name="v1.2.0")   # {"name", "body"} preview
```

## Assets

```python
asset = rel.upload_file("dist/app-1.3.0.tar.gz")             # content type guessed from the name
asset = rel.upload_asset("notes.txt", b"...", content_type="text/plain", label="Notes")

for a in rel.assets():
    print(a.name, a.size, a.download_count)
data = a.download()                         # bytes; works for private repositories too
a.edit(label="New label"); a.delete()
```
