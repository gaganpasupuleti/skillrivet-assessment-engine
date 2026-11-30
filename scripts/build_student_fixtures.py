#!/usr/bin/env python3
"""Build disposable student fixture Git repositories (factory only)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

FACTORY = Path(__file__).resolve().parents[2]
ENGINE = Path(__file__).resolve().parents[1]
FIXTURES = ENGINE / "student-fixtures"
PY_DIST = FACTORY / "skillrivet-learning-content/projects/PY-002/v1.0.0/modes/ready-to-run/dist"
JV_DIST = FACTORY / "skillrivet-learning-content/projects/JV-009/v1.0.0/modes/ready-to-run/dist"
MAP_PATH = ENGINE / "sandbox/student-source-map.json"

EXPECTED = {
    "PY-002-good": "pass",
    "PY-002-bad-inventory": "fail",
    "PY-002-bad-auth": "fail",
    "PY-002-missing-file": "fail",
    "PY-002-alt-valid": "pass",
    "PY-002-corrected-bad": "fail",
    "PY-002-corrected-good": "pass",
    "JV-009-good": "pass",
    "JV-009-bad-order": "fail",
    "JV-009-bad-rest": "fail",
    "JV-009-bad-auth": "fail",
    "JV-009-compile-fail": "fail",
    "JV-009-alt-valid": "pass",
    "JV-009-corrected-bad": "fail",
    "JV-009-corrected-good": "pass",
}


def git_run(args: list[str], cwd: Path) -> str:
    env = {**os.environ, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.hooksPath", "GIT_CONFIG_VALUE_0": os.devnull}
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {proc.stderr}")
    return proc.stdout.strip()


def remove_tree(dest: Path) -> None:
    if not dest.exists():
        return
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(dest)], check=False, capture_output=True)
    else:
        shutil.rmtree(dest, ignore_errors=True)
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)


def copy_tree(src: Path, dest: Path) -> None:
    remove_tree(dest)
    shutil.copytree(
        src,
        dest,
        ignore=shutil.ignore_patterns(
            ".venv", "__pycache__", "reports", "target", "data", ".git", "http-client.private.env.json"
        ),
    )
    purge_sensitive_files(dest)


def purge_sensitive_files(root: Path) -> None:
    for name in ("http-client.private.env.json", ".env", "http-requests-log.http"):
        for p in root.rglob(name):
            if p.is_file():
                p.unlink(missing_ok=True)
    for idea in root.rglob(".idea"):
        if idea.is_dir():
            shutil.rmtree(idea, ignore_errors=True)


def copy_jv_dist(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copytree(JV_DIST / "app", dest / "app", dirs_exist_ok=True)
    shutil.copytree(JV_DIST / "scripts", dest / "scripts", dirs_exist_ok=True)
    purge_sensitive_files(dest)


def init_repo(repo_dir: Path, message: str) -> str:
    repo_dir.mkdir(parents=True, exist_ok=True)
    if (repo_dir / ".git").exists():
        remove_tree(repo_dir / ".git")
    git_run(["init", "-b", "main"], repo_dir)
    git_run(["add", "-A"], repo_dir)
    git_run(["commit", "-m", message], repo_dir)
    return git_run(["rev-parse", "HEAD"], repo_dir)


def commit_change(repo_dir: Path, message: str) -> str:
    git_run(["add", "-A"], repo_dir)
    git_run(["commit", "-m", message], repo_dir)
    return git_run(["rev-parse", "HEAD"], repo_dir)


def entry(fixture_key: str, project_id: str, url: str, repo_rel: str, sha: str, variant: str) -> dict:
    return {
        "fixtureKey": fixture_key,
        "projectId": project_id,
        "githubRepositoryUrl": url,
        "localRepo": repo_rel,
        "factoryRoot": ".",
        "commitSha": sha,
        "variant": variant,
        "expectedOutcome": EXPECTED.get(fixture_key, "unknown"),
    }


def write_maps(entries: list[dict]) -> None:
    m: dict = {}
    for e in entries:
        m[e["githubRepositoryUrl"]] = e
        m[f"{e['githubRepositoryUrl']}#{e['commitSha'].lower()}"] = e
    MAP_PATH.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    # Also index by fixtureKey+sha for precise lookup
    manifest = FIXTURES / "manifest.json"
    manifest.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")


def build_py_fixtures(entries: list[dict]) -> None:
    if not PY_DIST.is_dir():
        raise SystemExit(f"Missing PY dist — run learning-content build_packages first: {PY_DIST}")

    good_py = FIXTURES / "PY-002-good"
    copy_tree(PY_DIST, good_py)
    entries.append(entry("PY-002-good", "PY-002", "https://github.com/skillrivet-fixtures/stockflow-good", "skillrivet-assessment-engine/student-fixtures/PY-002-good", init_repo(good_py, "Correct StockFlow"), "correct"))

    bad_inv = FIXTURES / "PY-002-bad-inventory"
    copy_tree(PY_DIST, bad_inv)
    svc = bad_inv / "app/inventory/services.py"
    text = svc.read_text(encoding="utf-8")
    text = text.replace('return False, "Cannot reduce stock below zero."', 'return True, "ok"')
    svc.write_text(text, encoding="utf-8")
    entries.append(entry("PY-002-bad-inventory", "PY-002", "https://github.com/skillrivet-fixtures/stockflow-bad-inventory", "skillrivet-assessment-engine/student-fixtures/PY-002-bad-inventory", init_repo(bad_inv, "Broken inventory rule"), "defect-inventory"))

    bad_auth = FIXTURES / "PY-002-bad-auth"
    copy_tree(PY_DIST, bad_auth)
    svc_auth = bad_auth / "app/inventory/services.py"
    text = svc_auth.read_text(encoding="utf-8")
    text = text.replace(
        "return row and check_password_hash(row[\"password_hash\"], password)",
        'return row and (lambda h, p: False)(row["password_hash"], password)',
    )
    svc_auth.write_text(text, encoding="utf-8")
    entries.append(entry("PY-002-bad-auth", "PY-002", "https://github.com/skillrivet-fixtures/stockflow-bad-auth", "skillrivet-assessment-engine/student-fixtures/PY-002-bad-auth", init_repo(bad_auth, "Broken login verifier"), "defect-auth"))

    missing = FIXTURES / "PY-002-missing-file"
    copy_tree(PY_DIST, missing)
    (missing / "app/inventory/models.py").unlink(missing_ok=True)
    entries.append(entry("PY-002-missing-file", "PY-002", "https://github.com/skillrivet-fixtures/stockflow-missing-file", "skillrivet-assessment-engine/student-fixtures/PY-002-missing-file", init_repo(missing, "Missing models.py"), "defect-missing-file"))

    alt = FIXTURES / "PY-002-alt-valid"
    copy_tree(PY_DIST, alt)
    (alt / "README-STUDENT.md").write_text("# Alternate valid layout notes\n", encoding="utf-8")
    entries.append(entry("PY-002-alt-valid", "PY-002", "https://github.com/skillrivet-fixtures/stockflow-alt-valid", "skillrivet-assessment-engine/student-fixtures/PY-002-alt-valid", init_repo(alt, "Alternate valid implementation"), "alt-valid"))

    corrected = FIXTURES / "PY-002-corrected"
    copy_tree(PY_DIST, corrected)
    svc_c = corrected / "app/inventory/services.py"
    svc_c.write_text(svc_c.read_text(encoding="utf-8").replace('return False, "Cannot reduce stock below zero."', 'return True, "ok"'), encoding="utf-8")
    shutil.rmtree(corrected / ".git", ignore_errors=True)
    git_run(["init", "-b", "main"], corrected)
    git_run(["add", "-A"], corrected)
    git_run(["commit", "-m", "First submit — inventory defect"], corrected)
    sha_bad_c = git_run(["rev-parse", "HEAD"], corrected)
    svc_c.write_text(svc_c.read_text(encoding="utf-8").replace('return True, "ok"', 'return False, "Cannot reduce stock below zero."'), encoding="utf-8")
    sha_good_c = commit_change(corrected, "Corrected resubmission — inventory rule restored")
    url_c = "https://github.com/skillrivet-fixtures/stockflow-corrected"
    entries.append(entry("PY-002-corrected-bad", "PY-002", url_c, "skillrivet-assessment-engine/student-fixtures/PY-002-corrected", sha_bad_c, "corrected-bad"))
    entries.append(entry("PY-002-corrected-good", "PY-002", url_c, "skillrivet-assessment-engine/student-fixtures/PY-002-corrected", sha_good_c, "corrected-good"))


def build_jv_fixtures(entries: list[dict]) -> None:
    if not JV_DIST.is_dir():
        raise SystemExit(f"Missing JV dist: {JV_DIST}")

    good_jv = FIXTURES / "JV-009-good"
    copy_jv_dist(good_jv)
    entries.append(entry("JV-009-good", "JV-009", "https://github.com/skillrivet-fixtures/retailflow-good", "skillrivet-assessment-engine/student-fixtures/JV-009-good", init_repo(good_jv, "Correct RetailFlow"), "correct"))

    bad_order = FIXTURES / "JV-009-bad-order"
    copy_jv_dist(bad_order)
    po = bad_order / "app/src/main/java/com/store/managementapplication/services/PurchaseOrderService.java"
    po.write_text(
        po.read_text(encoding="utf-8").replace(
            "return purchaseOrderRepository.save(purchaseOrder);",
            "throw new RuntimeException(\"Student defect: purchase order save blocked\");",
        ),
        encoding="utf-8",
    )
    entries.append(entry("JV-009-bad-order", "JV-009", "https://github.com/skillrivet-fixtures/retailflow-bad-order", "skillrivet-assessment-engine/student-fixtures/JV-009-bad-order", init_repo(bad_order, "Broken purchase order totals"), "defect-order"))

    bad_rest = FIXTURES / "JV-009-bad-rest"
    copy_jv_dist(bad_rest)
    ic = bad_rest / "app/src/main/java/com/store/managementapplication/controllers/ItemController.java"
    ic.write_text("package com.store.managementapplication.controllers;\n\nimport org.springframework.web.bind.annotation.RestController;\n\n@RestController\npublic class ItemController { /* student removed endpoints */ }\n", encoding="utf-8")
    entries.append(entry("JV-009-bad-rest", "JV-009", "https://github.com/skillrivet-fixtures/retailflow-bad-rest", "skillrivet-assessment-engine/student-fixtures/JV-009-bad-rest", init_repo(bad_rest, "Broken REST surface"), "defect-rest"))

    bad_auth = FIXTURES / "JV-009-bad-auth"
    copy_jv_dist(bad_auth)
    sec = bad_auth / "app/src/main/java/com/store/managementapplication/config/SecurityConfiguration.java"
    sec.write_text(sec.read_text(encoding="utf-8").replace(".anyRequest().authenticated()", ".anyRequest().permitAll()"), encoding="utf-8")
    entries.append(entry("JV-009-bad-auth", "JV-009", "https://github.com/skillrivet-fixtures/retailflow-bad-auth", "skillrivet-assessment-engine/student-fixtures/JV-009-bad-auth", init_repo(bad_auth, "Disabled API authentication"), "defect-auth"))

    compile = FIXTURES / "JV-009-compile-fail"
    copy_jv_dist(compile)
    app = compile / "app/src/main/java/com/store/managementapplication/StoreManagementApplication.java"
    app.write_text(app.read_text(encoding="utf-8") + "\n// broken\npublic class __BROKEN__ {}\n", encoding="utf-8")
    entries.append(entry("JV-009-compile-fail", "JV-009", "https://github.com/skillrivet-fixtures/retailflow-compile-fail", "skillrivet-assessment-engine/student-fixtures/JV-009-compile-fail", init_repo(compile, "Does not compile"), "defect-compile"))

    alt = FIXTURES / "JV-009-alt-valid"
    copy_jv_dist(alt)
    (alt / "README-STUDENT.md").write_text("RetailFlow alternate valid notes\n", encoding="utf-8")
    entries.append(entry("JV-009-alt-valid", "JV-009", "https://github.com/skillrivet-fixtures/retailflow-alt-valid", "skillrivet-assessment-engine/student-fixtures/JV-009-alt-valid", init_repo(alt, "Alternate valid RetailFlow"), "alt-valid"))

    corrected = FIXTURES / "JV-009-corrected"
    copy_jv_dist(corrected)
    ic = corrected / "app/src/main/java/com/store/managementapplication/controllers/ItemController.java"
    ic.write_text("package com.store.managementapplication.controllers;\n\nimport org.springframework.web.bind.annotation.RestController;\n\n@RestController\npublic class ItemController { /* broken first */ }\n", encoding="utf-8")
    shutil.rmtree(corrected / ".git", ignore_errors=True)
    git_run(["init", "-b", "main"], corrected)
    git_run(["add", "-A"], corrected)
    git_run(["commit", "-m", "First submit — broken REST"], corrected)
    sha_bad = git_run(["rev-parse", "HEAD"], corrected)
    src_ic = JV_DIST / "app/src/main/java/com/store/managementapplication/controllers/ItemController.java"
    shutil.copy2(src_ic, ic)
    sha_good = commit_change(corrected, "Corrected RetailFlow REST restored")
    url = "https://github.com/skillrivet-fixtures/retailflow-corrected"
    entries.append(entry("JV-009-corrected-bad", "JV-009", url, "skillrivet-assessment-engine/student-fixtures/JV-009-corrected", sha_bad, "corrected-bad"))
    entries.append(entry("JV-009-corrected-good", "JV-009", url, "skillrivet-assessment-engine/student-fixtures/JV-009-corrected", sha_good, "corrected-good"))


def main() -> int:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    build_py_fixtures(entries)
    build_jv_fixtures(entries)
    write_maps(entries)
    catalog = FIXTURES / "FIXTURE_CATALOG.md"
    lines = ["# Student fixture catalog\n", "| fixtureKey | expected | SHA |\n", "| --- | --- | --- |\n"]
    for e in entries:
        lines.append(f"| {e['fixtureKey']} | {e['expectedOutcome']} | `{e['commitSha']}` |\n")
    catalog.write_text("".join(lines), encoding="utf-8")
    print(f"Built {len(entries)} fixture commits -> {MAP_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())