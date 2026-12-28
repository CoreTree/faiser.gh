# Activity

Wraps [Activity](https://docs.github.com/en/rest/activity): stars, watching,
notifications and events.

## Stars

```python
gh.star("octo/project"); gh.unstar("octo/project")
gh.has_starred("octo/project")
for repo in gh.starred(sort="created"):       # yours
    print(repo.full_name)
gh.user("octocat").starred()                 # anyone's
repo.stargazer_count()                       # anyone
repo.stargazers()                            # User objects; admins and collaborators only
```

In July 2026 GitHub [restricted the stargazer and watcher lists](https://github.blog/changelog/2026-06-30-upcoming-access-restrictions-to-public-api-endpoints-and-ui-views/)
to the repository's admins and collaborators. Anyone else gets `NotFound` (or an empty
list). The count and `repo.stargazers_count` are still public.

## Watching

```python
repo.watch()                                 # all activity
repo.watch(ignored=True)                     # never notify
repo.subscription()                          # {"subscribed", "ignored", ...} or None
repo.unwatch()
repo.watchers()                              # User objects; admins and collaborators only
gh.watched()                                 # repos you watch (other users' lists are deprecated)
```

## Notifications

Needs a classic token with the `notifications` scope (fine-grained tokens can't read
notifications) or the `gh` CLI's token.

```python
for n in gh.notifications(participating=True):    # unread; all=True for read ones too
    print(n.reason, n.repository.full_name, n.title)
    issue_json = n.subject()                      # the issue/PR/release it's about
    n.mark_read()                                 # or n.mark_done(), n.mute(), n.unsubscribe()

repo.notifications(all=True)
gh.mark_notifications_read()                      # everything, up to now
```

## Events

```python
for e in gh.repo("octo/project").events():
    print(e.type, e.actor.login, e.created_at, e.payload)

gh.user("octocat").events(public_only=True)
gh.me().received_events()                     # your feed
gh.public_events()                            # the whole public firehose
```

Event lists cover the last 90 days and at most 300 events.
