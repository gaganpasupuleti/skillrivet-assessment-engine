"""Minimal GitHub REST client — server-side token only."""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from typing import Any

API = "https://api.github.com"
USER_AGENT = "SkillRivet-Assessment-Engine/1.0"


def _request(method: str, path: str, token: str, body: dict | None = None) -> Any:
    url = path if path.startswith("http") else f"{API}{path}"
    data = None
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            if not raw:
                return {}
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"GitHub API {method} {path} -> {e.code}: {detail}") from e


def dispatch_workflow(
    *,
    token: str,
    engine_owner: str,
    engine_repo: str,
    workflow_file: str,
    ref: str,
    inputs: dict,
) -> None:
    path = f"/repos/{engine_owner}/{engine_repo}/actions/workflows/{workflow_file}/dispatches"
    _request("POST", path, token, {"ref": ref, "inputs": inputs})


def list_workflow_runs(
    *,
    token: str,
    engine_owner: str,
    engine_repo: str,
    event: str = "workflow_dispatch",
    per_page: int = 15,
) -> list[dict]:
    path = f"/repos/{engine_owner}/{engine_repo}/actions/runs?event={event}&per_page={per_page}"
    data = _request("GET", path, token)
    return data.get("workflow_runs") or []


def get_workflow_run(*, token: str, engine_owner: str, engine_repo: str, run_id: int) -> dict:
    return _request("GET", f"/repos/{engine_owner}/{engine_repo}/actions/runs/{run_id}", token)


def list_run_artifacts(*, token: str, engine_owner: str, engine_repo: str, run_id: int) -> list[dict]:
    data = _request("GET", f"/repos/{engine_owner}/{engine_repo}/actions/runs/{run_id}/artifacts", token)
    return data.get("artifacts") or []


def fetch_bytes(url: str, token: str) -> bytes:
    """Download artifact zip; strip auth on redirect (CDN signed URL rejects Bearer)."""

    class _ArtifactRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return urllib.request.Request(newurl, headers={"User-Agent": USER_AGENT})

    opener = urllib.request.build_opener(_ArtifactRedirect)
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with opener.open(req, timeout=120) as resp:
        return resp.read()