"""Functional scoring (Phase 7 — functionality only)."""

from __future__ import annotations


def compute_functional_score(results: list[dict]) -> dict:
    mandatory = [r for r in results if r.get("mandatory", True)]
    passed = sum(1 for r in mandatory if r["status"] == "PASS")
    failed = sum(1 for r in mandatory if r["status"] == "FAIL")
    total = len(mandatory) or 1
    percent = round(100.0 * passed / total, 1)
    return {
        "functionalPercent": percent,
        "mandatoryPassed": passed,
        "mandatoryFailed": failed,
        "mandatoryTotal": total,
    }


def overall_assessment_status(results: list[dict]) -> str:
    mandatory = [r for r in results if r.get("mandatory", True)]
    if not mandatory:
        return "blocked"
    if any(r["status"] == "FAIL" for r in mandatory):
        return "failed"
    if all(r["status"] == "PASS" for r in mandatory):
        return "passed"
    if any(r["status"] == "NOT_IMPLEMENTED" for r in mandatory):
        return "blocked"
    return "partial"