"""Execution isolation policy — no arbitrary student code on bare Windows host."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess


def isolation_status() -> dict:
    docker = shutil.which("docker")
    controlled = os.environ.get("SKILLRIVET_ALLOW_CONTROLLED_FIXTURE_EXEC", "").strip() == "1"
    return {
        "hostOs": platform.system(),
        "dockerAvailable": bool(docker),
        "controlledFixtureExecAllowed": controlled,
        "bareMetalStudentExecAllowed": False,
    }


def may_execute_student_source(*, acquisition_method: str, source_root: str, fixture_key: str | None) -> dict:
    """Return {allowed, reason, boundary}."""
    st = isolation_status()
    if acquisition_method == "local-fixture-map" and fixture_key and st["controlledFixtureExecAllowed"]:
        root = source_root.replace("\\", "/")
        if "/student-fixtures/" in root or "\\student-fixtures\\" in source_root:
            return {
                "allowed": True,
                "reason": "Factory-controlled fixture under student-fixtures/",
                "boundary": "controlled-fixture",
            }
    if st["dockerAvailable"] and os.environ.get("SKILLRIVET_DOCKER_ISOLATION", "").strip() == "1":
        return {
            "allowed": True,
            "reason": "Docker isolation flag enabled (operator responsibility)",
            "boundary": "docker",
        }
    if st["hostOs"] == "Windows":
        return {
            "allowed": False,
            "reason": "Student application execution disabled on Windows host without Docker isolation.",
            "boundary": "blocked",
        }
    return {
        "allowed": False,
        "reason": "Set SKILLRIVET_ALLOW_CONTROLLED_FIXTURE_EXEC=1 for mapped student-fixtures only, or enable Docker.",
        "boundary": "blocked",
    }