"""Repository contents: https://docs.github.com/en/rest/repos/contents"""

from __future__ import annotations

import base64
from typing import Any

from .models import Resource


class Content(Resource):
    """A file, directory entry, symlink or submodule.

    Files fetched one at a time carry their bytes: :attr:`decoded` and :attr:`text`.
    Entries from a directory listing do not; call :meth:`fetch` for those.
    """

    path: str
    sha: str
    type: str

    def __repr__(self) -> str:
        return f"Content({self.raw.get('type')!r} {self.raw.get('path')!r})"

    @property
    def is_file(self) -> bool:
        return self.raw.get("type") == "file"

    @property
    def is_dir(self) -> bool:
        return self.raw.get("type") == "dir"

    @property
    def decoded(self) -> bytes:
        content = self.raw.get("content")
        if content is None:
            raise ValueError(f"{self.raw.get('path')!r} has no inline content; call .fetch() first")
        if self.raw.get("encoding") not in (None, "base64"):
            raise ValueError(f"unsupported encoding {self.raw.get('encoding')!r} (file over 1 MB?)")
        return base64.b64decode(content)

    @property
    def text(self) -> str:
        return self.decoded.decode("utf-8")

    def fetch(self) -> Content:
        """Re-fetch this entry by its API URL (which pins the ref it was listed at)."""
        return Content(self._r, self._r.json("GET", self.raw["url"]))


def encode(content: bytes | str) -> str:
    if isinstance(content, str):
        content = content.encode("utf-8")
    return base64.b64encode(content).decode("ascii")


def commit_payload(message: str, branch: str | None, committer: dict[str, str] | None, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"message": message, **{k: v for k, v in extra.items() if v is not None}}
    if branch is not None:
        payload["branch"] = branch
    if committer is not None:
        payload["committer"] = committer
    return payload
