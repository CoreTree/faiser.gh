from test_client import API, make

from github_mit import Notification, Repository


def test_star_and_has_starred():
    gh, s = make({
        ("PUT", f"{API}/user/starred/o/r"): (204, None, {}),
        ("GET", f"{API}/user/starred/o/r"): (204, None, {}),
        ("GET", f"{API}/user/starred/o/x"): (404, {"message": "Not Found"}, {}),
    })
    gh.star("o/r")
    assert gh.has_starred("o/r") and not gh.has_starred("o/x")


def test_notifications_bool_params_and_mark_read():
    t = {"id": "1", "unread": True, "url": f"{API}/notifications/threads/1", "subject": {"title": "Bug", "type": "Issue"}}
    gh, s = make({
        ("GET", f"{API}/notifications"): (200, [t], {}),
        ("PATCH", t["url"]): (205, None, {}),
    })
    [n] = gh.notifications(participating=True)
    assert s.calls[0]["params"] == {"per_page": 100, "all": "false", "participating": "true"}
    n.mark_read()
    assert n.unread is False and repr(n) == "Notification('Issue' 'Bug')"


def test_subscription_none_when_not_watching():
    gh, _ = make({("GET", f"{API}/repos/o/r/subscription"): (404, {"message": "Not Found"}, {})})
    assert Repository(gh.requester, {"full_name": "o/r"}).subscription() is None


def test_watch_ignored_payload():
    gh, s = make({("PUT", f"{API}/repos/o/r/subscription"): (200, {"subscribed": False, "ignored": True}, {})})
    Repository(gh.requester, {"full_name": "o/r"}).watch(ignored=True)
    assert s.calls[0]["json"] == {"subscribed": False, "ignored": True}
