"""Repository administration: webhooks and deploy keys.

https://docs.github.com/en/rest/repos/webhooks, https://docs.github.com/en/rest/deploy-keys
(creating, editing, forking, collaborators and topics are methods on ``Repository``).
"""

from __future__ import annotations

from typing import Any, Iterator

from .models import Resource


class Hook(Resource):
    id: int
    events: list[str]

    def __repr__(self) -> str:
        return f"Hook({self.raw.get('id')} {self.raw.get('config', {}).get('url')!r})"

    def edit(self, **fields: Any) -> Hook:
        """``config``, ``events``, ``add_events``, ``remove_events``, ``active``."""
        self.raw = self._r.json("PATCH", self.raw["url"], json=fields)
        return self

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])

    def ping(self) -> None:
        """Send a ``ping`` event."""
        self._r.request("POST", self.raw["ping_url"])

    def test(self) -> None:
        """Re-deliver the latest ``push`` event (if the hook subscribes to push)."""
        self._r.request("POST", self.raw["test_url"])

    def deliveries(self) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self.raw['url']}/deliveries")

    def delivery(self, delivery_id: int) -> dict[str, Any]:
        """Full request and response of one delivery."""
        return self._r.json("GET", f"{self.raw['url']}/deliveries/{delivery_id}")

    def redeliver(self, delivery_id: int) -> None:
        self._r.request("POST", f"{self.raw['url']}/deliveries/{delivery_id}/attempts")


class DeployKey(Resource):
    id: int
    title: str
    read_only: bool

    def __repr__(self) -> str:
        return f"DeployKey({self.raw.get('id')} {self.raw.get('title')!r})"

    def delete(self) -> None:
        self._r.request("DELETE", self.raw["url"])
