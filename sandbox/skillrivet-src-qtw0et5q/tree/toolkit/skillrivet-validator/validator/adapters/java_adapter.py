"""JV-009 RetailFlow validation operations."""

from __future__ import annotations

import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from validator.security import safe_child


def _app_dir(root: Path) -> Path:
    app = safe_child(root, "app")
    if not app or not app.is_dir():
        raise FileNotFoundError("app/ directory not found")
    return app


def _mvn_invocation(root: Path) -> tuple[list[str], Path]:
    """Use Maven wrapper from app/ (wrapper files live under app/.mvn)."""
    app = _app_dir(root)
    w = safe_child(root, "app/mvnw.cmd")
    if w and w.is_file():
        return [str(w)], app
    # Fallback: system Maven on PATH
    return ["mvn"], app


def _run_cmd(cmd: list[str], cwd: Path, timeout: int) -> tuple[int, str, str]:
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _http_status(url: str, timeout: int = 8) -> tuple[int, str]:
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        return e.code, f"HTTP {e.code}"
    except Exception as e:
        return 0, str(e)


def execute_check(check_id: str, root: Path, check: dict) -> tuple[str, str, str, int]:
    timeout = int(check.get("timeoutSeconds") or 60)

    if check.get("implementationStatus") == "planned" and check_id not in {
        "JV009-DB-001",
        "JV009-AUTH-001",
        "JV009-API-001",
        "JV009-WEB-001",
        "JV009-RUN-001",
    }:
        return "NOT_IMPLEMENTED", "Check planned but not wired in validator", "", ""

    if check_id == "JV009-ENV-001":
        code, out, err = _run_cmd(["java", "-version"], root, timeout)
        blob = (out + err).lower()
        ok = code == 0 and ("17" in blob or "version \"17" in blob)
        return ("PASS" if ok else "FAIL"), (err or out)[:300], out, err

    if check_id == "JV009-FS-001":
        paths = ["app/pom.xml", "app/src/main/java"]
        missing = [p for p in paths if not safe_child(root, p) or not safe_child(root, p).exists()]
        if missing:
            return "FAIL", f"Missing: {', '.join(missing)}", "", ""
        return "PASS", "Maven Spring layout OK", "", ""

    if check_id == "JV009-DEPS-001":
        try:
            mvn_cmd, mvn_cwd = _mvn_invocation(root)
        except FileNotFoundError as e:
            return "FAIL", str(e), "", ""
        code, out, err = _run_cmd(mvn_cmd + ["-q", "dependency:resolve"], mvn_cwd, timeout)
        return ("PASS" if code == 0 else "FAIL"), (err or out)[-400:], out, err

    if check_id == "JV009-BUILD-001":
        try:
            mvn_cmd, mvn_cwd = _mvn_invocation(root)
        except FileNotFoundError as e:
            return "FAIL", str(e), "", ""
        code, out, err = _run_cmd(mvn_cmd + ["-q", "test-compile"], mvn_cwd, timeout)
        return ("PASS" if code == 0 else "FAIL"), (err or out)[-400:], out, err

    if check_id == "JV009-TEST-001":
        bat = safe_child(root, "scripts/test_windows.bat")
        if not bat:
            return "FAIL", "scripts/test_windows.bat missing", "", ""
        code, out, err = _run_cmd(["cmd", "/c", str(bat)], root, min(timeout, 900))
        return ("PASS" if code == 0 else "FAIL"), (out or err)[-500:], out, err

    if check_id == "JV009-DB-001":
        db = safe_child(root, "app/data/retailflow.mv.db")
        if db and db.is_file():
            return "PASS", "H2 file exists (stop JVM before replacing)", "", ""
        return "SKIPPED", "H2 file not created yet — run app once after SETUP", "", ""

    if check_id in ("JV009-RUN-001", "JV009-WEB-001"):
        code, obs = _http_status("http://127.0.0.1:8080/login", timeout=min(timeout, 15))
        ok = code == 200
        if not ok:
            return "FAIL", f"RetailFlow not reachable ({obs}). Run START.bat; ensure single JVM.", "", obs
        return "PASS", obs, "", ""

    if check_id == "JV009-AUTH-001":
        return "NOT_IMPLEMENTED", "JWT REST auth validated via integration tests (JV009-TEST-001)", "", ""

    if check_id == "JV009-API-001":
        return "NOT_IMPLEMENTED", "REST items API covered by integration tests when JVM tests pass", "", ""

    return "NOT_IMPLEMENTED", check.get("description", ""), "", ""