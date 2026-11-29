#!/usr/bin/env python3
"""Publish Phase 10B pilot repos to GitHub (mono-repo per language, one commit per fixture variant)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
FIXTURES = ENGINE / "student-fixtures"
MANIFEST = FIXTURES / "manifest.json"
OWNER = os.environ.get("SKILLRIVET_GITHUB_OWNER", "gaganpasupuleti")
PY_REPO = f"{OWNER}/skillrivet-student-fixtures-python"
JV_REPO = f"{OWNER}/skillrivet-student-fixtures-java"
ENGINE_REPO = f"{OWNER}/skillrivet-assessment-engine"


def git(*args: str, cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def build_mono_fixture_repo(entries: list[dict], remote_name: str, work: Path) -> dict[str, str]:
    """Return mapping fixtureKey -> commit sha pushed to remote main."""
    work.mkdir(parents=True, exist_ok=True)
    git("init", "-b", "main", cwd=work)
    shas: dict[str, str] = {}
    for e in entries:
        key = e["fixtureKey"]
        local = ENGINE / e["localRepo"].replace("skillrivet-assessment-engine/", "").replace("/", os.sep)
        if not local.is_dir():
            raise SystemExit(f"Missing fixture tree: {local}")
        for child in work.iterdir():
            if child.name != ".git":
                shutil.rmtree(child) if child.is_dir() else child.unlink()
        for item in local.iterdir():
            if item.name == ".git":
                continue
            dest = work / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)
        marker = work / ".skillrivet"
        marker.mkdir(exist_ok=True)
        (marker / "fixture.json").write_text(
            json.dumps({"fixtureKey": key, "variant": e.get("variant"), "projectId": e.get("projectId")}, indent=2) + "\n",
            encoding="utf-8",
        )
        git("add", "-A", cwd=work)
        st = subprocess.run(["git", "status", "--porcelain"], cwd=work, capture_output=True, text=True)
        if not st.stdout.strip():
            git("commit", "--allow-empty", "-m", f"Fixture {key} ({e['variant']}) marker", cwd=work)
        else:
            git("commit", "-m", f"Fixture {key} ({e['variant']})", cwd=work)
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=work, text=True).strip()
        shas[key] = sha
    if subprocess.run(["git", "remote", "get-url", "origin"], cwd=work, capture_output=True).returncode == 0:
        git("remote", "remove", "origin", cwd=work)
    git("remote", "add", "origin", f"https://github.com/{remote_name}.git", cwd=work)
    git("push", "-u", "origin", "main", "--force", cwd=work)
    return shas


def push_engine_repo() -> None:
    """Push current engine tree (excluding nested fixture .git)."""
    subprocess.run(["gh", "repo", "create", ENGINE_REPO, "--private", "--source", str(ENGINE), "--remote", "origin", "--push"],
                   check=False)
    # If repo exists, push manually
    r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ENGINE, capture_output=True, text=True)
    if r.returncode != 0:
        git("remote", "add", "origin", f"https://github.com/{ENGINE_REPO}.git", cwd=ENGINE)
    git("push", "-u", "origin", "main", cwd=ENGINE)


def update_manifest_remote(py_shas: dict[str, str], jv_shas: dict[str, str]) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    py_url = f"https://github.com/{PY_REPO}"
    jv_url = f"https://github.com/{JV_REPO}"
    remote_map: dict[str, dict] = {}
    for e in manifest:
        key = e["fixtureKey"]
        if e["projectId"] == "PY-002":
            e["githubRepositoryUrl"] = py_url
            sha = py_shas.get(key)
        else:
            e["githubRepositoryUrl"] = jv_url
            sha = jv_shas.get(key)
        if sha:
            e["commitSha"] = sha
            e["remotePublished"] = True
            remote_map[e["githubRepositoryUrl"]] = e
            remote_map[f"{e['githubRepositoryUrl']}#{sha.lower()}"] = e
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    catalog = FIXTURES / "FIXTURE_CATALOG.md"
    lines = ["# Student fixture catalog (remote pilot)\n", f"Python: `{py_url}` · Java: `{jv_url}`\n\n", "| fixtureKey | expected | remote SHA |\n", "| --- | --- | --- |\n"]
    for e in manifest:
        lines.append(f"| {e['fixtureKey']} | {e.get('expectedOutcome', '?')} | `{e['commitSha']}` |\n")
    catalog.write_text("".join(lines), encoding="utf-8")
    map_path = ENGINE / "sandbox/student-source-map.json"
    map_path.write_text(json.dumps(remote_map, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {MANIFEST} and {map_path}")


def main() -> int:
    if not MANIFEST.is_file():
        raise SystemExit("Run build_student_fixtures.py first")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    py_entries = [e for e in manifest if e["projectId"] == "PY-002"]
    jv_entries = [e for e in manifest if e["projectId"] == "JV-009"]

    for name in (ENGINE_REPO, PY_REPO, JV_REPO):
        subprocess.run(["gh", "repo", "view", name], capture_output=True)
        if subprocess.run(["gh", "repo", "view", name], capture_output=True).returncode != 0:
            subprocess.run(["gh", "repo", "create", name, "--private", "--confirm"], check=True)

    with tempfile.TemporaryDirectory() as td:
        py_shas = build_mono_fixture_repo(py_entries, PY_REPO, Path(td) / "py")
    with tempfile.TemporaryDirectory() as td:
        jv_shas = build_mono_fixture_repo(jv_entries, JV_REPO, Path(td) / "jv")

    push_engine_repo()
    update_manifest_remote(py_shas, jv_shas)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())