"""Security alerts and advisories, reached through ``repo.security``.

https://docs.github.com/en/rest/code-scanning, https://docs.github.com/en/rest/dependabot/alerts,
https://docs.github.com/en/rest/secret-scanning, https://docs.github.com/en/rest/security-advisories
"""

from __future__ import annotations

from typing import Any, Iterator

from .errors import NotFound
from .models import Resource


class Alert(Resource):
    """A code-scanning, Dependabot or secret-scanning alert. Identified by ``number``."""

    number: int
    state: str

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Alert) and self.raw.get("url") == other.raw.get("url")

    def __hash__(self) -> int:
        return hash((Alert, self.raw.get("url")))

    def __repr__(self) -> str:
        kind = self.raw.get("url", "").split("/")[-3]  # code-scanning / dependabot / secret-scanning
        return f"Alert({kind} #{self.raw.get('number')} {self.raw.get('state')!r})"

    def update(self, state: str, **fields: Any) -> Alert:
        """Dismiss or resolve. Code scanning: ``dismissed_reason``, ``dismissed_comment``.
        Dependabot: ``dismissed_reason``, ``dismissed_comment``. Secret scanning: ``resolution``,
        ``resolution_comment``."""
        self.raw = self._r.json("PATCH", self.raw["url"], json={"state": state, **fields})
        return self


class Security:
    def __init__(self, requester: Any, full_name: str):
        self._r = requester
        self._repo = f"/repos/{full_name}"

    def __repr__(self) -> str:
        return f"Security({self._repo[7:]!r})"

    def _alerts(self, kind: str, params: dict[str, Any]) -> Iterator[Alert]:
        for item in self._r.paginate(f"{self._repo}/{kind}/alerts", params=params):
            yield Alert(self._r, item)

    # code scanning
    def code_scanning_alerts(self, **params: Any) -> Iterator[Alert]:
        """``params``: ``state`` (open/closed/dismissed/fixed), ``ref``, ``tool_name``, ``severity``."""
        return self._alerts("code-scanning", params)

    def code_scanning_alert(self, number: int) -> Alert:
        return Alert(self._r, self._r.json("GET", f"{self._repo}/code-scanning/alerts/{number}"))

    def code_scanning_analyses(self, **params: Any) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self._repo}/code-scanning/analyses", params=params)

    # dependabot
    def dependabot_alerts(self, **params: Any) -> Iterator[Alert]:
        """``params``: ``state``, ``severity``, ``ecosystem``, ``package``, ``scope``."""
        return self._alerts("dependabot", params)

    def dependabot_alert(self, number: int) -> Alert:
        return Alert(self._r, self._r.json("GET", f"{self._repo}/dependabot/alerts/{number}"))

    # secret scanning
    def secret_scanning_alerts(self, **params: Any) -> Iterator[Alert]:
        """``params``: ``state`` (open/resolved), ``secret_type``, ``resolution``, ``validity``."""
        return self._alerts("secret-scanning", params)

    def secret_scanning_alert(self, number: int) -> Alert:
        return Alert(self._r, self._r.json("GET", f"{self._repo}/secret-scanning/alerts/{number}"))

    def secret_locations(self, number: int) -> Iterator[dict[str, Any]]:
        yield from self._r.paginate(f"{self._repo}/secret-scanning/alerts/{number}/locations")

    # repository settings
    def vulnerability_alerts_enabled(self) -> bool:
        try:
            self._r.request("GET", f"{self._repo}/vulnerability-alerts")
        except NotFound:
            return False
        return True

    def set_vulnerability_alerts(self, enabled: bool) -> None:
        self._r.request("PUT" if enabled else "DELETE", f"{self._repo}/vulnerability-alerts")

    def set_automated_security_fixes(self, enabled: bool) -> None:
        self._r.request("PUT" if enabled else "DELETE", f"{self._repo}/automated-security-fixes")

    def set_private_vulnerability_reporting(self, enabled: bool) -> None:
        self._r.request("PUT" if enabled else "DELETE", f"{self._repo}/private-vulnerability-reporting")

    # advisories
    def advisories(self, **params: Any) -> Iterator[dict[str, Any]]:
        """Repository security advisories (``state``: triage, draft, published, closed)."""
        yield from self._r.paginate(f"{self._repo}/security-advisories", params=params)
