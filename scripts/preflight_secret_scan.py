#!/usr/bin/env python3
"""Scan paths staged for GitHub publish — exit 1 if likely secrets found."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}", re.I),
    re.compile(r"github_pat_[A-Za-z0-9_]+", re.I),
    re.compile(r"-----BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY-----"),
    re.compile(r"SKILLRIVET_GITHUB_APP_TOKEN\s*=\s*[^\s#]+"),
    re.compile(r"aws_secret_access_key\s*=\s*", re.I),
]
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", "sandbox/acquired", ".pytest_cache"}
SKIP_SUFFIX = {".pyc", ".png", ".jpg", ".gif", ".jar", ".zip", ".mv.db"}


def scan_tree(base: Path) -> list[str]:
    hits: list[str] = []
    for p in base.rglob("*"):
        if p.is_dir():
            if p.name in SKIP_DIRS or any(s in p.parts for s in SKIP_DIRS):
                continue
            continue
        if p.suffix.lower() in SKIP_SUFFIX:
            continue
        if any(s in p.parts for s in SKIP_DIRS):
            continue
        if p.name in (".env", "http-client.private.env.json"):
            hits.append(f"blocked file: {p.relative_to(base)}")
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if len(text) > 2_000_000:
            continue
        for pat in PATTERNS:
            if pat.search(text):
                hits.append(f"{p.relative_to(base)}: matches {pat.pattern[:40]}")
                break
    return hits


def main() -> int:
    targets = [ROOT]
    all_hits: list[str] = []
    for t in targets:
        all_hits.extend(scan_tree(t))
    if all_hits:
        print("SECRET SCAN FAILED:")
        for h in all_hits[:50]:
            print(" ", h)
        return 1
    print("Secret scan OK (heuristic)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())