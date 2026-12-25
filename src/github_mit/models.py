"""Resource objects.

Each model keeps the full JSON in ``.raw`` and exposes any key as an attribute,
so fields GitHub adds later are reachable without a library update. Commonly used
fields get typed properties; actions live as methods that reuse the client.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from ._http import Requester
    from .deployments import Deployment, Environment, Pages
    from .security import Security


class Resource:
    def __init__(self, requester: Requester, data: dict[str, Any]):
        self._r = requester
        self.raw = data

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_") or name == "raw":  # avoid recursion before __init__ ran
            raise AttributeError(name)
        try:
            return self.raw[name]
        except KeyError:
            raise AttributeError(f"{type(self).__name__} has no field {name!r}") from None

    def __eq__(self, other: object) -> bool:
        return type(self) is type(other) and self.raw.get("id") == other.raw.get("id")  # type: ignore[attr-defined]

    def __hash__(self) -> int:
        return hash((type(self), self.raw.get("id")))


class User(Resource):
    login: str
    id: int

    def __repr__(self) -> str:
        return f"User({self.login!r})"

    def repos(self, **params: Any) -> Iterator[Repository]:
        for item in self._r.paginate(f"/users/{self.login}/repos", params=params):
            yield Repository(self._r, item)


class Repository(Resource):
    full_name: str
    name: str
    id: int

    def __repr__(self) -> str:
        return f"Repository({self.full_name!r})"

    @property
    def owner(self) -> User:
        return User(self._r, self.raw["owner"])

    @property
    def pages(self) -> Pages:
        """GitHub Pages settings and builds."""
        from .deployments import Pages

        return Pages(self._r, self.full_name)

    @property
    def security(self) -> Security:
        """Code-scanning, Dependabot and secret-scanning alerts; security settings; advisories."""
        from .security import Security

        return Security(self._r, self.full_name)

    def issues(self, state: str = "open", **params: Any) -> Iterator[Issue]:
        """Issues *and* pull requests, as GitHub's issues endpoint returns both."""
        for item in self._r.paginate(f"/repos/{self.full_name}/issues", params={"state": state, **params}):
            yield Issue(self._r, item)

    def issue(self, number: int) -> Issue:
        return Issue(self._r, self._r.json("GET", f"/repos/{self.full_name}/issues/{number}"))

    def create_issue(self, title: str, body: str | None = None, **fields: Any) -> Issue:
        payload = {"title": title, **fields}
        if body is not None:
            payload["body"] = body
        return Issue(self._r, self._r.json("POST", f"/repos/{self.full_name}/issues", json=payload))

    # --- deployments and environments ------------------------------------------
    def deployments(self, **params: Any) -> Iterator[Deployment]:
        """``params``: ``sha``, ``ref``, ``task``, ``environment``."""
        from .deployments import Deployment

        for item in self._r.paginate(f"/repos/{self.full_name}/deployments", params=params):
            yield Deployment(self._r, item)

    def deployment(self, deployment_id: int) -> Deployment:
        from .deployments import Deployment

        return Deployment(self._r, self._r.json("GET", f"/repos/{self.full_name}/deployments/{deployment_id}"))

    def create_deployment(self, ref: str, environment: str = "production", **fields: Any) -> Deployment:
        """``fields``: ``task``, ``auto_merge``, ``required_contexts``, ``payload``, ``description``,
        ``transient_environment``, ``production_environment``."""
        from .deployments import Deployment

        payload = {"ref": ref, "environment": environment, **fields}
        return Deployment(self._r, self._r.json("POST", f"/repos/{self.full_name}/deployments", json=payload))

    def environments(self) -> Iterator[Environment]:
        from .deployments import Environment

        for item in self._r.paginate(f"/repos/{self.full_name}/environments", item_key="environments"):
            yield Environment(self._r, item)

    def environment(self, name: str) -> Environment:
        from .deployments import Environment

        return Environment(self._r, self._r.json("GET", f"/repos/{self.full_name}/environments/{name}"))

    def set_environment(self, name: str, **fields: Any) -> Environment:
        """Create or update. ``fields``: ``wait_timer``, ``reviewers``, ``prevent_self_review``,
        ``deployment_branch_policy``."""
        from .deployments import Environment

        data = self._r.json("PUT", f"/repos/{self.full_name}/environments/{name}", json=fields)
        return Environment(self._r, data)

    def delete_environment(self, name: str) -> None:
        self._r.request("DELETE", f"/repos/{self.full_name}/environments/{name}")


class Issue(Resource):
    number: int
    title: str
    state: str

    def __repr__(self) -> str:
        return f"Issue(#{self.number} {self.title!r})"

    @property
    def is_pull_request(self) -> bool:
        return "pull_request" in self.raw

    @property
    def user(self) -> User:
        return User(self._r, self.raw["user"])

    def comment(self, body: str) -> dict[str, Any]:
        return self._r.json("POST", f"{self.raw['url']}/comments", json={"body": body})

    def edit(self, **fields: Any) -> Issue:
        self.raw = self._r.json("PATCH", self.raw["url"], json=fields)
        return self
