"""GitHub Actions: https://docs.github.com/en/rest/actions

Reached through ``repo.actions``.
"""

from __future__ import annotations

import base64
from typing import Any, Iterator

from .errors import GitHubError
from .models import Resource, User


def _bytes(requester: Any, url: str) -> bytes:
    """GET something that redirects to blob storage (logs, artifact zips) and return the body."""
    return requester.request("GET", url).content


class Actions:
    def __init__(self, requester: Any, full_name: str):
        self._r = requester
        self._path = f"/repos/{full_name}/actions"

    def __repr__(self) -> str:
        return f"Actions({self._path.split('/', 2)[2].rsplit('/', 1)[0]!r})"

    # --- workflows ----------------------------------------------------------
    def workflows(self) -> Iterator[Workflow]:
        for item in self._r.paginate(f"{self._path}/workflows", item_key="workflows"):
            yield Workflow(self._r, item, self._path)

    def workflow(self, workflow: int | str) -> Workflow:
        """By id or file name (``"ci.yml"``)."""
        return Workflow(self._r, self._r.json("GET", f"{self._path}/workflows/{workflow}"), self._path)

    # --- runs ---------------------------------------------------------------
    def runs(self, **params: Any) -> Iterator[WorkflowRun]:
        """``params``: ``actor``, ``branch``, ``event``, ``status``, ``created``, ``head_sha``, ``exclude_pull_requests``."""
        for item in self._r.paginate(f"{self._path}/runs", params=params, item_key="workflow_runs"):
            yield WorkflowRun(self._r, item)

    def run(self, run_id: int) -> WorkflowRun:
        return WorkflowRun(self._r, self._r.json("GET", f"{self._path}/runs/{run_id}"))

    def job(self, job_id: int) -> WorkflowJob:
        return WorkflowJob(self._r, self._r.json("GET", f"{self._path}/jobs/{job_id}"))

    # --- artifacts ----------------------------------------------------------
    def artifacts(self, name: str | None = None) -> Iterator[Artifact]:
        params = {"name": name} if name else None
        for item in self._r.paginate(f"{self._path}/artifacts", params=params, item_key="artifacts"):
            yield Artifact(self._r, item)

    def artifact(self, artifact_id: int) -> Artifact:
        return Artifact(self._r, self._r.json("GET", f"{self._path}/artifacts/{artifact_id}"))

    # --- secrets ------------------------------------------------------------
    def secrets(self) -> Iterator[dict[str, Any]]:
        """Names and timestamps only; values can never be read back."""
        yield from self._r.paginate(f"{self._path}/secrets", item_key="secrets")

    def public_key(self) -> dict[str, str]:
        """``{"key_id", "key"}`` used to encrypt secret values."""
        return self._r.json("GET", f"{self._path}/secrets/public-key")

    def set_secret(self, name: str, value: str) -> None:
        """Create or update a secret. Needs ``pip install github-py-mit[actions]`` (PyNaCl)."""
        key = self.public_key()
        payload = {"encrypted_value": encrypt_secret(key["key"], value), "key_id": key["key_id"]}
        self._r.request("PUT", f"{self._path}/secrets/{name}", json=payload)

    def delete_secret(self, name: str) -> None:
        self._r.request("DELETE", f"{self._path}/secrets/{name}")

    # --- variables ----------------------------------------------------------
    def variables(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self._path}/variables", params={"per_page": 30}, item_key="variables")

    def variable(self, name: str) -> str:
        return self._r.json("GET", f"{self._path}/variables/{name}")["value"]

    def set_variable(self, name: str, value: str) -> None:
        """Create the variable, or update it if it exists."""
        from .errors import NotFound

        try:
            self._r.request("PATCH", f"{self._path}/variables/{name}", json={"name": name, "value": value})
        except NotFound:
            self._r.request("POST", f"{self._path}/variables", json={"name": name, "value": value})

    def delete_variable(self, name: str) -> None:
        self._r.request("DELETE", f"{self._path}/variables/{name}")


def encrypt_secret(public_key_b64: str, value: str) -> str:
    """Seal ``value`` for GitHub with libsodium (``crypto_box_seal``), base64-encoded."""
    try:
        from nacl import public
    except ImportError as exc:  # pragma: no cover
        raise GitHubError("setting secrets needs `pip install github-py-mit[actions]`") from exc
    box = public.SealedBox(public.PublicKey(base64.b64decode(public_key_b64)))
    return base64.b64encode(box.encrypt(value.encode("utf-8"))).decode("ascii")


class Workflow(Resource):
    id: int
    name: str
    path: str
    state: str

    def __init__(self, requester: Any, data: dict[str, Any], actions_path: str):
        super().__init__(requester, data)
        self._path = f"{actions_path}/workflows/{data['id']}"

    def __repr__(self) -> str:
        return f"Workflow({self.raw.get('name')!r} {self.raw.get('path')!r})"

    def runs(self, **params: Any) -> Iterator[WorkflowRun]:
        for item in self._r.paginate(f"{self._path}/runs", params=params, item_key="workflow_runs"):
            yield WorkflowRun(self._r, item)

    def dispatch(self, ref: str, inputs: dict[str, Any] | None = None) -> Any:
        """Trigger a ``workflow_dispatch`` run on branch or tag ``ref``."""
        payload: dict[str, Any] = {"ref": ref}
        if inputs:
            payload["inputs"] = inputs
        return self._r.json("POST", f"{self._path}/dispatches", json=payload)

    def enable(self) -> None:
        self._r.request("PUT", f"{self._path}/enable")

    def disable(self) -> None:
        self._r.request("PUT", f"{self._path}/disable")


class WorkflowRun(Resource):
    id: int
    status: str
    conclusion: str | None

    def __repr__(self) -> str:
        return f"WorkflowRun({self.raw.get('id')} {self.raw.get('name')!r} {self.raw.get('status')}/{self.raw.get('conclusion')})"

    @property
    def actor(self) -> User:
        return User(self._r, self.raw["actor"])

    def refresh(self) -> WorkflowRun:
        self.raw = self._r.json("GET", self.raw["url"])
        return self

    def jobs(self, filter: str = "latest") -> Iterator[WorkflowJob]:
        """``filter``: ``latest`` or ``all`` (every attempt)."""
        for item in self._r.paginate(self.raw["jobs_url"], params={"filter": filter}, item_key="jobs"):
            yield WorkflowJob(self._r, item)

    def artifacts(self) -> Iterator[Artifact]:
        for item in self._r.paginate(self.raw["artifacts_url"], item_key="artifacts"):
            yield Artifact(self._r, item)

    def cancel(self, force: bool = False) -> None:
        self._r.request("POST", f"{self.raw['url']}/{'force-cancel' if force else 'cancel'}")

    def rerun(self, failed_only: bool = False, debug: bool = False) -> None:
        action = "rerun-failed-jobs" if failed_only else "rerun"
        self._r.request("POST", f"{self.raw['url']}/{action}", json={"enable_debug_logging": debug})

    def approve(self) -> None:
        """Approve a run from a first-time contributor's fork."""
        self._r.request("POST", f"{self.raw['url']}/approve")

    def logs(self) -> bytes:
        """All job logs as a zip archive."""
        return _bytes(self._r, self.raw["logs_url"])

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])

    def delete_logs(self) -> None:
        self._r.request("DELETE", self.raw["logs_url"])


class WorkflowJob(Resource):
    id: int
    name: str
    status: str
    conclusion: str | None

    def __repr__(self) -> str:
        return f"WorkflowJob({self.raw.get('name')!r} {self.raw.get('status')}/{self.raw.get('conclusion')})"

    def logs(self) -> str:
        return _bytes(self._r, f"{self.raw['url']}/logs").decode("utf-8", errors="replace")

    def rerun(self, debug: bool = False) -> None:
        self._r.request("POST", f"{self.raw['url']}/rerun", json={"enable_debug_logging": debug})


class Artifact(Resource):
    id: int
    name: str

    def __repr__(self) -> str:
        return f"Artifact({self.raw.get('name')!r} {self.raw.get('size_in_bytes')}B)"

    def download(self) -> bytes:
        """The artifact as a zip archive. Expired artifacts raise an APIError (410)."""
        return _bytes(self._r, self.raw["archive_download_url"])

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])
