"""Trusted assessment check execution against a local source tree."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

SIMULATE = os.environ.get("SKILLRIVET_ASSESS_SIMULATE", "").strip()


def _python_exe(source_root: Path) -> str:
    if platform.system() == "Windows":
        venv = source_root / "app" / ".venv" / "Scripts" / "python.exe"
    else:
        venv = source_root / "app" / ".venv" / "bin" / "python"
    if venv.is_file():
        return str(venv)
    return sys.executable


def _run(cmd: list[str], cwd: Path, timeout: int) -> tuple[int, str, str]:
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def execute_check(check: dict, source_root: Path) -> dict:
    cid = check["checkId"]
    started = time.time()
    if SIMULATE == cid:
        return _result(check, "FAIL", "Simulated defect", "", "simulation", started)

    procedure = check.get("procedure")
    timeout = int(check.get("timeoutSeconds") or 900)
    rel_cwd = check.get("cwd") or "."
    cwd = (source_root / rel_cwd).resolve()
    if not str(cwd).startswith(str(source_root.resolve())):
        return _result(check, "FAIL", "cwd escapes source root", "", "", started)

    if procedure == "pytest":
        py = _python_exe(source_root)
        cmd = [py, "-m", "pytest", "-q"]
        if check.get("pytestPath"):
            cmd.append(check["pytestPath"])
        elif (source_root / "app" / "tests").is_dir() and (source_root / "tests").is_dir():
            cmd.extend(["app/tests", "tests"])
        elif (source_root / "tests").is_dir():
            cmd.append("tests")
        else:
            cmd.append("app/tests")
        code, out, err = _run(cmd, source_root, timeout)
        obs = (err or out)[-800:] if code != 0 else f"pytest OK ({len(out)} bytes stdout)"
        return _result(check, "PASS" if code == 0 else "FAIL", obs, out, err, started)

    if procedure == "maven-test":
        app = cwd if (cwd / "mvnw.cmd").is_file() or (cwd / "mvnw").is_file() else source_root / "app"
        mvnw = app / ("mvnw.cmd" if platform.system() == "Windows" else "mvnw")
        if not mvnw.is_file():
            return _result(check, "FAIL", "mvnw not found under app/", "", "", started)
        code, out, err = _run([str(mvnw), "-q", "test"], app, timeout)
        obs = (err or out)[-800:] if code != 0 else "mvn test OK"
        return _result(check, "PASS" if code == 0 else "FAIL", obs, out, err, started)

    if procedure == "maven-compile":
        app = source_root / "app"
        mvnw = app / ("mvnw.cmd" if platform.system() == "Windows" else "mvnw")
        code, out, err = _run([str(mvnw), "-q", "test-compile"], app, min(timeout, 600))
        obs = (err or out)[-500:]
        return _result(check, "PASS" if code == 0 else "FAIL", obs, out, err, started)

    if procedure == "pip-editable":
        app = source_root / "app"
        py = _python_exe(source_root)
        if py == sys.executable:
            code, out, err = _run([py, "-m", "pip", "install", "-q", "-e", str(app)], source_root, timeout)
        else:
            code, out, err = 0, "venv present", ""
        obs = (err or out)[-400:]
        return _result(check, "PASS" if code == 0 else "FAIL", obs, out, err, started)

    if procedure == "trusted-pytest":
        py = _python_exe(source_root)
        engine_root = Path(__file__).resolve().parents[2]
        trusted = check.get("trustedPath", "engine/trustedtests/py002")
        env = {**os.environ, "SKILLRIVET_STUDENT_ROOT": str(source_root)}
        proc = subprocess.run(
            [py, "-m", "pytest", "-q", str(engine_root / trusted)],
            cwd=engine_root,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        code, out, err = proc.returncode, proc.stdout, proc.stderr
        obs = (err or out)[-800:] if code != 0 else "trusted pytest OK"
        return _result(check, "PASS" if code == 0 else "FAIL", obs, out, err, started)

    if procedure == "import-factory":
        py = _python_exe(source_root)
        code, out, err = _run(
            [py, "-c", "from inventory.app import create_app; create_app()"],
            source_root,
            min(timeout, 120),
        )
        return _result(check, "PASS" if code == 0 else "FAIL", (err or out)[-400:], out, err, started)

    return _result(check, "NOT_IMPLEMENTED", procedure or "unknown", "", "", started)


def _result(check, status, observed, stdout, stderr, started):
    duration_ms = int((time.time() - started) * 1000)
    return {
        "checkId": check["checkId"],
        "status": status,
        "description": check.get("description", ""),
        "expectedBehavior": check.get("expectedBehavior", ""),
        "observedBehavior": observed[:2000],
        "stdoutTail": (stdout or "")[-1500:],
        "stderrTail": (stderr or "")[-1500:],
        "durationMs": duration_ms,
        "failureCategory": check.get("category") if status == "FAIL" else None,
        "repairIds": check.get("repairIds", []) if status == "FAIL" else [],
        "mandatory": check.get("mandatory", True),
        "category": check.get("category"),
    }


def run_suite(suite: dict, source_root: Path) -> list[dict]:
    source_root = Path(source_root).resolve()
    if not source_root.is_dir():
        raise FileNotFoundError(f"source root missing: {source_root}")
    results = []
    status_by: dict[str, str] = {}
    for check in suite.get("checks", []):
        cid = check["checkId"]
        prereqs = check.get("prerequisiteCheckIds") or []
        blocked = [p for p in prereqs if status_by.get(p) != "PASS"]
        if blocked:
            results.append(
                {
                    "checkId": cid,
                    "status": "BLOCKED",
                    "description": check.get("description", ""),
                    "expectedBehavior": check.get("expectedBehavior", ""),
                    "observedBehavior": f"Blocked by: {', '.join(blocked)}",
                    "mandatory": check.get("mandatory", True),
                    "category": check.get("category"),
                    "durationMs": 0,
                }
            )
            status_by[cid] = "BLOCKED"
            continue
        row = execute_check(check, source_root)
        results.append(row)
        status_by[cid] = row["status"]
    return results