"""Run trusted assessment commands inside a disposable Docker container (operator-managed)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

READ_ONLY_ROOT = "/student:ro"
ENGINE_ROOT = "/engine:ro"
WORKDIR = "/work"


def docker_available() -> bool:
    return bool(shutil.which("docker"))


def run_in_container(
    *,
    student_source: Path,
    engine_root: Path,
    command: list[str],
    timeout: int = 900,
    memory_mb: int = 2048,
    cpus: float = 1.0,
) -> tuple[int, str, str]:
    """Non-privileged, no socket, read-only student mount, ephemeral /work."""
    if not docker_available():
        return 1, "", "docker not available"
    if os.environ.get("SKILLRIVET_DOCKER_ISOLATION", "").strip() != "1":
        return 1, "", "SKILLRIVET_DOCKER_ISOLATION not enabled"

    student_source = student_source.resolve()
    engine_root = engine_root.resolve()
    label = f"skillrivet-assess-{os.getpid()}"

    docker_cmd = [
        "docker",
        "run",
        "--rm",
        "--init",
        "--label",
        label,
        "--network",
        "none",
        "--cpus",
        str(cpus),
        "--memory",
        f"{memory_mb}m",
        "--pids-limit",
        "128",
        "--read-only",
        "--tmpfs",
        f"{WORKDIR}:rw,noexec,nosuid,size=512m",
        "-v",
        f"{student_source}:{READ_ONLY_ROOT}",
        "-v",
        f"{engine_root}:{ENGINE_ROOT}",
        "-w",
        WORKDIR,
        "-e",
        "SKILLRIVET_STUDENT_ROOT=/student",
        "-e",
        "PYTHONPATH=/engine",
        os.environ.get("SKILLRIVET_DOCKER_IMAGE", "python:3.12-slim-bookworm"),
        *command,
    ]
    proc = subprocess.run(docker_cmd, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, proc.stdout, proc.stderr


def self_test() -> dict:
    """Factory smoke test — does not execute student code."""
    if not docker_available():
        return {"ok": False, "reason": "Docker CLI not installed"}
    proc = subprocess.run(
        ["docker", "version", "--format", "{{.Server.Version}}"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        return {"ok": False, "reason": "Docker daemon unreachable"}
    return {"ok": True, "serverVersion": proc.stdout.strip()}