#!/usr/bin/env python3
"""Merge remote pilot fixture entries into sandbox/student-source-map.json without removing dev keys."""

from __future__ import annotations

import json
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
MANIFEST = ENGINE / "student-fixtures/manifest.json"
PILOT = ENGINE / "docs/REMOTE_PILOT_RESULTS.json"
MAP_PATH = ENGINE / "sandbox/student-source-map.json"

REMOTE_PY = "https://github.com/gaganpasupuleti/skillrivet-student-fixtures-python"
REMOTE_JV = "https://github.com/gaganpasupuleti/skillrivet-student-fixtures-java"


def main() -> int:
    by_key = {e["fixtureKey"]: e for e in json.loads(MANIFEST.read_text(encoding="utf-8"))}
    remote = {k: v for k, v in json.loads(MAP_PATH.read_text(encoding="utf-8")).items()}
    if PILOT.is_file():
        for row in json.loads(PILOT.read_text(encoding="utf-8-sig")):
            key = row["fixtureKey"]
            base = by_key.get(key)
            if not base:
                continue
            url = REMOTE_PY if base["projectId"] == "PY-002" else REMOTE_JV
            sha = row["commitSha"].lower()
            entry = {
                **base,
                "githubRepositoryUrl": url,
                "commitSha": sha,
                "remotePublished": True,
                "expectedOutcome": row.get("expectedOutcome", base.get("expectedOutcome")),
            }
            remote[url] = entry
            remote[f"{url}#{sha}"] = entry
    MAP_PATH.write_text(json.dumps(remote, indent=2) + "\n", encoding="utf-8")
    print(f"Merged remote pilot keys into {MAP_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())