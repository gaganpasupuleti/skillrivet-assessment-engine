#!/usr/bin/env python3
"""Run authorized remote pilot matrix via platform API (dispatch must be enabled)."""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
MANIFEST = ENGINE / "student-fixtures/manifest.json"
API = os.environ.get("SKILLRIVET_API", "http://127.0.0.1:5194")

PILOT_KEYS = [
    "PY-002-good",
    "PY-002-bad-inventory",
    "JV-009-good",
    "JV-009-bad-order",
    "PY-002-corrected-good",
    "JV-009-corrected-good",
]


def post(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        f"{API}{path}",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def get(path: str) -> dict:
    with urllib.request.urlopen(f"{API}{path}", timeout=60) as resp:
        return json.loads(resp.read().decode())


def poll_until_done(submission_id: str, timeout: int = 2400) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        out = post(f"/api/submissions/{submission_id}/poll-github", {})
        if out.get("assessment"):
            return out
        if not out.get("pending"):
            return out
        time.sleep(15)
    return {"ok": False, "errors": ["poll timeout"]}


def main() -> int:
    manifest = {e["fixtureKey"]: e for e in json.loads(MANIFEST.read_text(encoding="utf-8"))}
    results = []
    for key in PILOT_KEYS:
        e = manifest[key]
        created = post("/api/submissions", {
            "projectId": e["projectId"],
            "learningPackageVersion": "1.0.0",
            "githubRepositoryUrl": e["githubRepositoryUrl"],
            "commitSha": e["commitSha"],
            "learningMode": "ready-to-run",
        })
        sub = created["submission"]
        t0 = time.time()
        disp = post(f"/api/submissions/{sub['submissionId']}/assess", {"providerMode": "github-actions", "force": True})
        run_id = disp.get("dispatch", {}).get("workflowRunId") or sub.get("githubWorkflowRunId")
        final = poll_until_done(sub["submissionId"]) if run_id else disp
        duration = int(time.time() - t0)
        status = final.get("submission", {}).get("assessmentStatus")
        vt = final.get("submission", {}).get("verificationType")
        overall = final.get("assessment", {}).get("report", {}).get("summary", {}).get("overallVerificationStatus")
        results.append({
            "fixtureKey": key,
            "expected": e.get("expectedOutcome"),
            "sha": e["commitSha"],
            "workflowRunId": run_id,
            "durationSec": duration,
            "status": status,
            "verificationType": vt,
            "overall": overall,
        })
        print(json.dumps(results[-1]))
    out = ENGINE / "docs/REMOTE_PILOT_RESULTS.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())