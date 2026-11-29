"""GitHub Actions provider — dispatch and poll (activation requires server credentials)."""

from __future__ import annotations

import os


def github_provider_ready() -> dict:
    token = os.environ.get("SKILLRIVET_GITHUB_APP_TOKEN", "").strip()
    if os.environ.get("SKILLRIVET_GITHUB_DISPATCH", "").strip() != "1":
        return {"ready": False, "reason": "SKILLRIVET_GITHUB_DISPATCH not enabled"}
    if not token:
        return {"ready": False, "reason": "SKILLRIVET_GITHUB_APP_TOKEN missing"}
    return {"ready": True, "reason": "Configured for operator testing only"}


def dispatch_assessment(*_a, **_k) -> dict:
    st = github_provider_ready()
    if not st["ready"]:
        return {"ok": False, "errors": [st["reason"]]}
    return {"ok": False, "errors": ["Dispatch implementation pending authorized org setup"]}