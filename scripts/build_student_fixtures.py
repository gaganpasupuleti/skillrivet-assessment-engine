#!/usr/bin/env python3
"""Build disposable student fixture Git repositories (factory only)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parents[2]
ENGINE = Path(__file__).resolve().parents[1]
FIXTURES = ENGINE / "student-fixtures"
PY_DIST = FACTORY / "skillrivet-learning-content/projects/PY-002/v1.0.0/modes/ready-to-run/dist"
JV_DIST = FACTORY / "skillrivet-learning-content/projects/JV-009/v1.0.0/modes/ready-to-run/dist"
MAP_PATH = ENGINE / "sandbox/student-source-map.json"


def git_run(args: list[str], cwd: Path) -> str:
    env = {**os.environ, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.hooksPath", "GIT_CONFIG_VALUE_0": os.devnull}
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {proc.stderr}")
    return proc.stdout.strip()


def copy_tree(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".venv", "__pycache__", "reports", "target", "data", ".git"))


def init_repo(repo_dir: Path, message: str) -> str:
    repo_dir.mkdir(parents=True, exist_ok=True)
    if (repo_dir / ".git").exists():
        shutil.rmtree(repo_dir / ".git")
    git_run(["init", "-b", "main"], repo_dir)
    git_run(["add", "-A"], repo_dir)
    git_run(["commit", "-m", message], repo_dir)
    return git_run(["rev-parse", "HEAD"], repo_dir)


def write_maps(entries: list[dict]) -> None:
    m = {e["githubRepositoryUrl"]: e for e in entries}
    MAP_PATH.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []

    # PY-002 good
    good_py = FIXTURES / "PY-002-good"
    copy_tree(PY_DIST, good_py)
    sha_good_py = init_repo(good_py, "Student StockFlow — correct submission")
    url_py_good = "https://github.com/skillrivet-fixtures/stockflow-good"
    entries.append(
        {
            "fixtureKey": "PY-002-good",
            "projectId": "PY-002",
            "githubRepositoryUrl": url_py_good,
            "localRepo": "skillrivet-assessment-engine/student-fixtures/PY-002-good",
            "factoryRoot": ".",
            "commitSha": sha_good_py,
            "variant": "correct",
        }
    )

    # PY-002 bad inventory
    bad_inv = FIXTURES / "PY-002-bad-inventory"
    copy_tree(PY_DIST, bad_inv)
    svc = bad_inv / "app/inventory/services.py"
    text = svc.read_text(encoding="utf-8")
    text = text.replace('return False, "Cannot reduce stock below zero."', 'return True, "ok"')
    svc.write_text(text, encoding="utf-8")
    sha_bad = init_repo(bad_inv, "Student StockFlow — broken inventory validation")
    url_py_bad = "https://github.com/skillrivet-fixtures/stockflow-bad-inventory"
    entries.append(
        {
            "fixtureKey": "PY-002-bad-inventory",
            "projectId": "PY-002",
            "githubRepositoryUrl": url_py_bad,
            "localRepo": "skillrivet-assessment-engine/student-fixtures/PY-002-bad-inventory",
            "factoryRoot": ".",
            "commitSha": sha_bad,
            "variant": "defect-inventory",
        }
    )

    # JV-009 good (student layout: app at root of repo like submission)
    good_jv = FIXTURES / "JV-009-good"
    good_jv.mkdir(parents=True, exist_ok=True)
    shutil.copytree(JV_DIST / "app", good_jv / "app", dirs_exist_ok=True)
    shutil.copytree(JV_DIST / "scripts", good_jv / "scripts", dirs_exist_ok=True)
    sha_good_jv = init_repo(good_jv, "Student RetailFlow — correct submission")
    url_jv_good = "https://github.com/skillrivet-fixtures/retailflow-good"
    entries.append(
        {
            "fixtureKey": "JV-009-good",
            "projectId": "JV-009",
            "githubRepositoryUrl": url_jv_good,
            "localRepo": "skillrivet-assessment-engine/student-fixtures/JV-009-good",
            "factoryRoot": ".",
            "commitSha": sha_good_jv,
            "variant": "correct",
        }
    )

    write_maps(entries)
    manifest = FIXTURES / "manifest.json"
    manifest.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    print(f"Built {len(entries)} student fixture repos; map -> {MAP_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())