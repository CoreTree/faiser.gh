import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from test_client import API, FakeSession

from github_mit import App, GitHub
from github_mit.auth import AuthError, device_flow


@pytest.fixture(scope="module")
def keypair():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption()).decode()
    return pem, key.public_key()


def test_app_jwt_is_cached_and_valid(keypair):
    pem, pub = keypair
    app = App(42, pem)
    token = app.jwt()
    assert app.jwt() == token
    claims = jwt.decode(token, pub, algorithms=["RS256"])
    assert claims["iss"] == "42" and claims["exp"] - claims["iat"] <= 600


def test_app_endpoints_use_jwt(keypair):
    pem, _ = keypair
    s = FakeSession({
        ("GET", f"{API}/app/installations"): (200, [{"id": 7, "account": {"login": "acme"}}], {}),
        ("POST", f"{API}/app/installations/7/access_tokens"): (201, {"token": "ghs_x"}, {}),
    })
    gh = GitHub(App(42, pem), session=s)
    [inst] = gh.app_installations()
    assert repr(inst) == "Installation(7 on 'acme')"
    assert inst.create_token(permissions={"contents": "read"})["token"] == "ghs_x"
    assert s.calls[1]["json"] == {"permissions": {"contents": "read"}}
    assert s.calls[0]["headers"]["Authorization"].startswith("Bearer ey")


class FakeResp:
    def __init__(self, data, status=200):
        self._data, self.status_code, self.content = data, status, b"x"

    def json(self):
        return self._data


def test_device_flow_polls_until_approved(monkeypatch):
    answers = iter([
        FakeResp({"device_code": "dc", "user_code": "ABCD-1234", "verification_uri": "https://github.com/login/device",
                  "expires_in": 900, "interval": 5}),
        FakeResp({"error": "authorization_pending"}),
        FakeResp({"error": "slow_down", "interval": 10}),
        FakeResp({"access_token": "gho_new", "token_type": "bearer"}),
    ])
    sent = []
    monkeypatch.setattr("requests.post", lambda url, **kw: sent.append((url, kw["data"])) or next(answers))
    slept, shown = [], []
    tok = device_flow("cid", ["repo"], prompt=shown.append, sleep=slept.append)
    assert tok.headers() == {"Authorization": "Bearer gho_new"}
    assert shown[0].user_code == "ABCD-1234" and "dc" not in repr(shown[0])
    assert slept == [5, 5, 10]
    assert sent[0] == ("https://github.com/login/device/code", {"client_id": "cid", "scope": "repo"})
    assert sent[1][1]["grant_type"] == "urn:ietf:params:oauth:grant-type:device_code"


def test_device_flow_denied(monkeypatch):
    answers = iter([
        FakeResp({"device_code": "dc", "user_code": "X", "verification_uri": "u", "expires_in": 900}),
        FakeResp({"error": "access_denied", "error_description": "The user denied the request"}),
    ])
    monkeypatch.setattr("requests.post", lambda url, **kw: next(answers))
    with pytest.raises(AuthError, match="denied"):
        device_flow("cid", prompt=lambda c: None, sleep=lambda s: None)
