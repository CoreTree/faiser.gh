# Issue comments and events

Wraps [Issue comments](https://docs.github.com/en/rest/issues/comments),
[Issue events](https://docs.github.com/en/rest/issues/events) and the
[Timeline](https://docs.github.com/en/rest/issues/timeline). Pull requests are issues here
too, so all of this works on PR conversations (diff comments live in [Pull requests](pull-requests.md)).

## Comments

```python
issue = repo.issue(12)

c = issue.comment("Thanks, looking into it.")       # IssueComment
for c in issue.comments(since="2026-12-01T00:00:00Z"):
    print(c.user.login, c.created_at, c.body)

c.edit("Thanks! Fixed in #13.")
c.delete()

repo.issue_comments(sort="updated", direction="desc")   # every issue in the repo
repo.issue_comment(123456789)                           # by id; .issue_number tells you where
```

## Events and the timeline

```python
for e in issue.events():                 # IssueEvent: closed, labeled, assigned, renamed…
    print(e.event, e.actor and e.actor.login, e.created_at)

for item in issue.timeline():            # comments and events interleaved, oldest first
    print(type(item).__name__, item.raw.get("event"))

repo.issue_events()                      # events across the repository
```

## Locking

```python
issue.lock("too heated")                 # off-topic, too heated, resolved, spam, or no reason
issue.unlock()
```
