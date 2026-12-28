import base64

from test_client import API, make

from github_mit import Repository
from github_mit.actions import encrypt_secret

A = f"{API}/repos/o/r/actions"


def actions(gh):
    return Repository(gh.requester, {"full_name": "o/r"}).actions


def test_workflows_runs_dispatch():
    gh, s = make({
        ("GET", f"{A}/workflows/ci.yml"): (200, {"id": 3, "name": "CI", "path": ".github/workflows/ci.yml"}, {}),
        ("POST", f"{A}/workflows/3/dispatches"): (204, None, {}),
        ("GET", f"{A}/workflows/3/runs"): (200, {"total_count": 1, "workflow_runs": [{"id": 9, "status": "completed"}]}, {}),
    })
    wf = actions(gh).workflow("ci.yml")
    wf.dispatch("main", {"level": "debug"})
    assert s.calls[1]["json"] == {"ref": "main", "inputs": {"level": "debug"}}
    assert [r.id for r in wf.runs(branch="main")] == [9]


def test_run_actions():
    run = {"id": 9, "url": f"{A}/runs/9", "jobs_url": f"{A}/runs/9/jobs"}
    gh, s = make({
        ("GET", f"{A}/runs/9"): (200, run, {}),
        ("POST", f"{A}/runs/9/rerun-failed-jobs"): (201, None, {}),
        ("GET", f"{A}/runs/9/jobs"): (200, {"total_count": 1, "jobs": [{"id": 1, "name": "build"}]}, {}),
    })
    r = actions(gh).run(9)
    r.rerun(failed_only=True)
    assert s.calls[1]["json"] == {"enable_debug_logging": False}
    assert [j.name for j in r.jobs(filter="all")] == ["build"]


def test_set_secret_encrypts():
    from nacl import public
    sk = public.PrivateKey.generate()
    pk = base64.b64encode(bytes(sk.public_key)).decode()
    gh, s = make({
        ("GET", f"{A}/secrets/public-key"): (200, {"key_id": "k1", "key": pk}, {}),
        ("PUT", f"{A}/secrets/TOKEN"): (201, None, {}),
    })
    actions(gh).set_secret("TOKEN", "s3cret")
    sent = s.calls[1]["json"]
    assert sent["key_id"] == "k1"
    assert public.SealedBox(sk).decrypt(base64.b64decode(sent["encrypted_value"])) == b"s3cret"
    assert "s3cret" not in str(sent)


def test_set_variable_falls_back_to_create():
    gh, s = make({
        ("PATCH", f"{A}/variables/ENV"): (404, {"message": "Not Found"}, {}),
        ("POST", f"{A}/variables"): (201, None, {}),
    })
    actions(gh).set_variable("ENV", "prod")
    assert s.calls[1]["json"] == {"name": "ENV", "value": "prod"}


def test_encrypt_secret_roundtrip_is_random():
    from nacl import public
    pk = base64.b64encode(bytes(public.PrivateKey.generate().public_key)).decode()
    assert encrypt_secret(pk, "x") != encrypt_secret(pk, "x")
