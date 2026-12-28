"""The Git database: refs, blobs, trees, commits and annotated tags.

https://docs.github.com/en/rest/git — reached through ``repo.git``.
"""

from __future__ import annotations

import base64
from typing import Any, Iterator


class Git:
    def __init__(self, requester: Any, full_name: str):
        self._r = requester
        self._path = f"/repos/{full_name}/git"

    def __repr__(self) -> str:
        return f"Git({self._path[7:-4]!r})"

    @staticmethod
    def _ref(ref: str) -> str:
        """Accept ``refs/heads/x``, ``heads/x`` or ``tags/x``."""
        return ref[5:] if ref.startswith("refs/") else ref

    # refs
    def ref(self, ref: str) -> dict[str, Any]:
        """``ref`` is ``heads/main`` or ``tags/v1`` (a ``refs/`` prefix is fine)."""
        return self._r.json("GET", f"{self._path}/ref/{self._ref(ref)}")

    def refs(self, prefix: str = "") -> Iterator[dict[str, Any]]:
        """Refs starting with ``prefix`` (``heads/``, ``tags/v1``…); all refs if empty."""
        yield from self._r.paginate(f"{self._path}/matching-refs/{self._ref(prefix)}")

    def create_ref(self, ref: str, sha: str) -> dict[str, Any]:
        """``ref`` must be fully qualified; ``heads/x`` is expanded to ``refs/heads/x``."""
        full = ref if ref.startswith("refs/") else f"refs/{ref}"
        return self._r.json("POST", f"{self._path}/refs", json={"ref": full, "sha": sha})

    def create_branch(self, name: str, sha: str) -> dict[str, Any]:
        return self.create_ref(f"heads/{name}", sha)

    def update_ref(self, ref: str, sha: str, force: bool = False) -> dict[str, Any]:
        return self._r.json("PATCH", f"{self._path}/refs/{self._ref(ref)}", json={"sha": sha, "force": force})

    def delete_ref(self, ref: str) -> None:
        self._r.request("DELETE", f"{self._path}/refs/{self._ref(ref)}")

    # blobs
    def blob(self, sha: str) -> bytes:
        data = self._r.json("GET", f"{self._path}/blobs/{sha}")
        return base64.b64decode(data["content"]) if data.get("encoding") == "base64" else data["content"].encode()

    def create_blob(self, content: bytes | str) -> str:
        """Returns the blob SHA."""
        if isinstance(content, str):
            content = content.encode("utf-8")
        payload = {"content": base64.b64encode(content).decode("ascii"), "encoding": "base64"}
        return self._r.json("POST", f"{self._path}/blobs", json=payload)["sha"]

    # trees
    def tree(self, sha: str, recursive: bool = False) -> dict[str, Any]:
        """``sha`` may be a tree SHA, a commit SHA or a branch name. Check ``truncated`` for huge trees."""
        params = {"recursive": "1"} if recursive else None
        return self._r.json("GET", f"{self._path}/trees/{sha}", params=params)

    def create_tree(self, entries: list[dict[str, Any]], base_tree: str | None = None) -> str:
        """``entries``: ``{"path", "mode" ("100644"…), "type" ("blob"/"tree"), "sha" or "content"}``.
        A ``sha`` of ``None`` deletes the path from ``base_tree``. Returns the tree SHA."""
        payload: dict[str, Any] = {"tree": entries}
        if base_tree:
            payload["base_tree"] = base_tree
        return self._r.json("POST", f"{self._path}/trees", json=payload)["sha"]

    # commits
    def commit(self, sha: str) -> dict[str, Any]:
        return self._r.json("GET", f"{self._path}/commits/{sha}")

    def create_commit(
        self,
        message: str,
        tree: str,
        parents: list[str],
        author: dict[str, str] | None = None,
        committer: dict[str, str] | None = None,
        signature: str | None = None,
    ) -> str:
        """Returns the new commit SHA. Point a branch at it with :meth:`update_ref`."""
        payload: dict[str, Any] = {"message": message, "tree": tree, "parents": parents}
        for key, value in (("author", author), ("committer", committer), ("signature", signature)):
            if value is not None:
                payload[key] = value
        return self._r.json("POST", f"{self._path}/commits", json=payload)["sha"]

    # annotated tags
    def tag(self, sha: str) -> dict[str, Any]:
        return self._r.json("GET", f"{self._path}/tags/{sha}")

    def create_tag(
        self, tag: str, message: str, object_sha: str, type: str = "commit", tagger: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """Creates the tag *object* and its ``refs/tags/<tag>`` ref."""
        payload: dict[str, Any] = {"tag": tag, "message": message, "object": object_sha, "type": type}
        if tagger:
            payload["tagger"] = tagger
        obj = self._r.json("POST", f"{self._path}/tags", json=payload)
        self.create_ref(f"tags/{tag}", obj["sha"])
        return obj

    # convenience
    def commit_files(
        self, branch: str, message: str, files: dict[str, bytes | str | None], *, force: bool = False
    ) -> str:
        """Commit several file changes to ``branch`` at once; ``None`` deletes a path. Returns the commit SHA."""
        head = self.ref(f"heads/{branch}")["object"]["sha"]
        base_tree = self.commit(head)["tree"]["sha"]
        entries = [
            {"path": path, "mode": "100644", "type": "blob", "sha": None if data is None else self.create_blob(data)}
            for path, data in files.items()
        ]
        sha = self.create_commit(message, self.create_tree(entries, base_tree), [head])
        self.update_ref(f"heads/{branch}", sha, force=force)
        return sha
