#!/usr/bin/env python3
"""Verify GitHub App auth and apply local + repository configuration (no secrets printed)."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
PLATFORM_SERVER = ENGINE.parent / "skillrivet-platform" / "server"
ENV_LOCAL = PLATFORM_SERVER / ".env.local"


def main() -> int:
    p = argparse.ArgumentParser(description="Apply SkillRivet GitHub App configuration")
    p.add_argument("--app-id", required=True)
    p.add_argument("--installation-id", required=True)
    p.add_argument("--private-key-file", required=True, type=Path)
    p.add_argument("--engine-repo", default="gaganpasupuleti/skillrivet-assessment-engine")
    p.add_argument("--set-dispatch", action="store_true", help="Set SKILLRIVET_GITHUB_DISPATCH=1 in .env.local")
    args = p.parse_args()

    key_path = args.private_key_file.expanduser().resolve()
    if not key_path.is_file():
        print(f"Private key not found: {key_path}", file=sys.stderr)
        return 2

    pem = key_path.read_text(encoding="utf-8")
    os.environ["SKILLRIVET_GITHUB_APP_ID"] = args.app_id.strip()
    os.environ["SKILLRIVET_GITHUB_APP_INSTALLATION_ID"] = args.installation_id.strip()
    os.environ["SKILLRIVET_GITHUB_APP_PRIVATE_KEY_PATH"] = str(key_path)

    sys.path.insert(0, str(ENGINE))
    from engine.providers.github_app_auth import refresh_installation_token  # noqa: E402

    t1 = refresh_installation_token(force=True)
    if not t1:
        print("Installation token refresh failed", file=sys.stderr)
        return 1
    t2 = refresh_installation_token(force=True)
    if not t2:
        print("Second refresh failed", file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "tokenLength": len(t1), "refreshTwice": True}))

    owner, name = args.engine_repo.split("/", 1)
    subprocess.run(
        ["gh", "secret", "set", "SKILLRIVET_GITHUB_APP_ID", "-R", args.engine_repo, "--body", args.app_id.strip()],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "gh",
            "secret",
            "set",
            "SKILLRIVET_GITHUB_APP_PRIVATE_KEY",
            "-R",
            args.engine_repo,
            "--body",
            pem,
        ],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "gh",
            "secret",
            "set",
            "SKILLRIVET_GITHUB_APP_INSTALLATION_ID",
            "-R",
            args.engine_repo,
            "--body",
            args.installation_id.strip(),
        ],
        check=True,
        capture_output=True,
    )
    print(f"Set App secrets on {args.engine_repo}")

    lines = [
        "# SkillRivet platform — local operator config (gitignored)",
        f"SKILLRIVET_GITHUB_APP_ID={args.app_id.strip()}",
        f"SKILLRIVET_GITHUB_APP_INSTALLATION_ID={args.installation_id.strip()}",
        f"SKILLRIVET_GITHUB_APP_PRIVATE_KEY_PATH={key_path}",
        "SKILLRIVET_ASSESSMENT_ENGINE_REPO=" + args.engine_repo,
        "SKILLRIVET_ASSESSMENT_ENGINE_REF=main",
        "SKILLRIVET_GITHUB_MAX_CONCURRENT=2",
        "SKILLRIVET_GITHUB_SYNC_POLL=0",
        "# Uncomment after billing review:",
        "# SKILLRIVET_GITHUB_DISPATCH=1",
    ]
    if args.set_dispatch:
        lines = [ln for ln in lines if not ln.startswith("# SKILLRIVET_GITHUB_DISPATCH")]
        lines.append("SKILLRIVET_GITHUB_DISPATCH=1")

    ENV_LOCAL.parent.mkdir(parents=True, exist_ok=True)
    ENV_LOCAL.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {ENV_LOCAL}")
    print(
        "Remove repository secret SKILLRIVET_STUDENT_REPO_READ_TOKEN after pushing App-token workflows.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())