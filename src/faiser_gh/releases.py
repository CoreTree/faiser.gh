"""Releases and release assets: https://docs.github.com/en/rest/releases"""

from __future__ import annotations

import mimetypes
import re
from pathlib import Path
from typing import Any, Iterator

from .models import Resource, User

# Python's built-in type table only: the global `mimetypes` functions also read the
# Windows registry and /etc/mime.types, so the same file would otherwise upload with
# a different Content-Type depending on the machine (e.g. .zip on Windows).
_MIME = mimetypes.MimeTypes()


class Release(Resource):
    id: int
    tag_name: str

    def __repr__(self) -> str:
        return f"Release({self.raw.get('tag_name')!r})"

    @property
    def author(self) -> User:
        return User(self._r, self.raw["author"])

    def edit(self, **fields: Any) -> Release:
        """``tag_name``, ``name``, ``body``, ``draft``, ``prerelease``, ``make_latest``…"""
        self.raw = self._r.json("PATCH", self.raw["url"], json=fields)
        return self

    def delete(self) -> None:
        """Deletes the release; the git tag stays."""
        self._r.request("DELETE", self.raw["url"])

    def assets(self) -> Iterator[ReleaseAsset]:
        for item in self._r.paginate(f"{self.raw['url']}/assets"):
            yield ReleaseAsset(self._r, item)

    def upload_asset(
        self,
        name: str,
        data: bytes,
        content_type: str | None = None,
        label: str | None = None,
    ) -> ReleaseAsset:
        """Upload bytes as an asset. ``content_type`` is guessed from ``name`` when omitted."""
        url = re.sub(r"\{.*\}$", "", self.raw["upload_url"])
        ctype = content_type or _MIME.guess_type(name)[0] or "application/octet-stream"
        params = {"name": name, **({"label": label} if label else {})}
        resp = self._r.request("POST", url, params=params, data=data, headers={"Content-Type": ctype})
        return ReleaseAsset(self._r, resp.json())

    def upload_file(self, path: str | Path, name: str | None = None, **kwargs: Any) -> ReleaseAsset:
        path = Path(path)
        return self.upload_asset(name or path.name, path.read_bytes(), **kwargs)


class ReleaseAsset(Resource):
    id: int
    name: str

    def __repr__(self) -> str:
        return f"ReleaseAsset({self.raw.get('name')!r})"

    def download(self) -> bytes:
        """The asset's bytes (works for private repos, unlike ``browser_download_url``)."""
        return self._r.request("GET", self.raw["url"], headers={"Accept": "application/octet-stream"}).content

    def edit(self, **fields: Any) -> ReleaseAsset:
        """``name``, ``label``, ``state``."""
        self.raw = self._r.json("PATCH", self.raw["url"], json=fields)
        return self

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])
