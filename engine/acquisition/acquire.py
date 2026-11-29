"""Acquire exact commit from mapped GitHub URL or local fixture repository."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from engine.submission.validate import normalize_github_url

FULL_SHA = re.compile(r"^[a-f0-9]{40}$", re.I)
SHORT_SHA = re.compile(r"^[a-f0-9]{7,40}$", re.I)
MAX_ARCHIVE_MB = int(os.environ.get("SKILLRIVET_MAX_SOURCE_MB", "250"))


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_map() -> dict:
    path = _repo_root() / "sandbox" / "student-source-map.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _run_git(args: list[str], cwd: Path, timeout: int = 120) -> tuple[int, str, str]:
    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "core.hooksPath",
        "GIT_CONFIG_VALUE_0": os.devnull,
    }
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _safe_extract_dir(base: Path) -> Path:
    base = base.resolve()
    tmp = Path(tempfile.mkdtemp(prefix="skillrivet-src-", dir=base.parent))
    return tmp


def _verify_tree_safe(root: Path) -> list[str]:
    errors: list[str] = []
    root = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root):
        if ".git" in dirnames:
            dirnames.remove(".git")
        for name in filenames:
            p = Path(dirpath) / name
            try:
                if p.is_symlink():
                    errors.append(f"Symlink rejected: {p.relative_to(root)}")
            except ValueError:
                errors.append("Path traversal")
        total = sum(f.stat().st_size for f in root.rglob("*") if f.is_file())
        if total > MAX_ARCHIVE_MB * 1024 * 1024:
            errors.append(f"Source exceeds {MAX_ARCHIVE_MB}MB")
            break
    return errors


def resolve_commit(repo: Path, requested: str) -> tuple[str | None, list[str]]:
    code, out, err = _run_git(["rev-parse", "--verify", requested + "^{commit}"], repo)
    if code != 0:
        code, out, err = _run_git(["rev-parse", "--verify", requested], repo)
    if code != 0:
        return None, [f"Commit {requested} not found: {err or out}"]
    return out.strip().lower(), []


def materialize_commit(repo: Path, commit_sha: str, dest_parent: Path) -> tuple[Path | None, list[str]]:
    dest = _safe_extract_dir(dest_parent)
    code, _, err = _run_git(
        ["archive", f"--format=tar", commit_sha, "-o", str(dest / "src.tar")],
        repo,
        timeout=300,
    )
    if code != 0:
        shutil.rmtree(dest, ignore_errors=True)
        return None, [f"git archive failed: {err}"]
    import tarfile

    with tarfile.open(dest / "src.tar") as tf:
        tf.extractall(dest / "tree", filter="data")
    tree = dest / "tree"
    (dest / "src.tar").unlink(missing_ok=True)
    safe_errs = _verify_tree_safe(tree)
    if safe_errs:
        shutil.rmtree(dest, ignore_errors=True)
        return None, safe_errs
    return tree, []


def acquire_submission_source(
    *,
    github_repository_url: str,
    commit_sha: str,
    project_id: str,
) -> dict:
    """Return {ok, errors, sourceRoot, resolvedSha, acquisitionMethod, fixtureKey?}."""
    url = normalize_github_url(github_repository_url)
    if not url:
        return {"ok": False, "errors": ["Invalid GitHub repository URL"]}
    if not SHORT_SHA.match(commit_sha):
        return {"ok": False, "errors": ["Invalid commit SHA"]}

    student_map = _load_map()
    sha_key = f"{url}#{commit_sha.lower()}"
    entry = student_map.get(sha_key) or student_map.get(url)
    if entry:
        if entry.get("projectId") != project_id:
            return {"ok": False, "errors": ["Fixture projectId mismatch"]}
        raw_root = entry.get("factoryRoot", "..")
        factory = (_repo_root().parent if raw_root in {".", ".."} else Path(raw_root)).resolve()
        repo = (factory / entry["localRepo"]).resolve()
        if not repo.is_dir():
            return {"ok": False, "errors": [f"Fixture repo missing: {entry['localRepo']}"]}
        full, verr = resolve_commit(repo, commit_sha.lower())
        if not full:
            return {"ok": False, "errors": verr}
        work_base = _repo_root() / "sandbox" / "acquired"
        work_base.mkdir(parents=True, exist_ok=True)
        tree, terr = materialize_commit(repo, full, work_base)
        if not tree:
            return {"ok": False, "errors": terr}
        return {
            "ok": True,
            "sourceRoot": str(tree),
            "resolvedSha": full,
            "acquisitionMethod": "local-fixture-map",
            "fixtureKey": entry.get("fixtureKey"),
            "errors": [],
        }

    public_allowed = os.environ.get("SKILLRIVET_ALLOW_PUBLIC_GITHUB_CLONE", "").strip() == "1"
    if not public_allowed:
        return {
            "ok": False,
            "errors": [
                "Repository not in approved fixture map and public GitHub clone is disabled. "
                "Configure GitHub App or add fixture mapping for development.",
            ],
        }

    return {"ok": False, "errors": ["Public GitHub clone path reserved for authorized activation — not enabled."]}