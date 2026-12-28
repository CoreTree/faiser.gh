# Labels and milestones

Wraps [Labels](https://docs.github.com/en/rest/issues/labels) and
[Milestones](https://docs.github.com/en/rest/issues/milestones).

## Labels

```python
for label in repo.labels():
    print(label.name, label.color)

bug = repo.create_label("bug", color="d73a4a", description="Something is broken")
repo.label("good first issue").edit(color="7057ff")
bug.edit(new_name="type: bug")
bug.delete()
```

Colors are hex without `#` (a leading `#` is stripped on create). Names with spaces or
slashes are URL-quoted for you.

## Labelling issues

```python
issue = repo.issue(12)
issue.labels()                     # from the fetched issue, no request
issue.add_labels("bug", "p1")
issue.set_labels("bug")            # replace; set_labels() with no names clears
issue.remove_label("p1")
```

Each of these returns the issue's new label list and updates `issue.raw["labels"]`.

## Milestones

```python
for m in repo.milestones(state="all", sort="due_on"):
    print(m.number, m.title, m.open_issues, m.due_on)

m = repo.create_milestone("v2.0", due_on="2027-03-01T00:00:00Z", description="...")
repo.milestone(3).edit(title="v2.0.1")
m.close(); m.delete()
m.labels()                          # labels used by issues in the milestone

issue.milestone                     # Milestone or None
issue.edit(milestone=m.number)      # assign; milestone=None to clear
```
