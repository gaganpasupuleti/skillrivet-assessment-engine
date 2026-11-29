"""Assessment report assembly."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from engine import ASSESSMENT_VERSION, REPORT_SCHEMA_VERSION
from engine.scoring.score import compute_functional_score, overall_assessment_status


def load_suite(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_report(
    *,
    submission: dict,
    suite: dict,
    results: list[dict],
    execution_provider: str,
    verification_type: str = "submitted-source",
    workflow_run_id: str | None = None,
    reference_application_commit: str | None = None,
) -> dict:
    counts = {s: 0 for s in ("PASS", "FAIL", "BLOCKED", "SKIPPED", "NOT_IMPLEMENTED")}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1

    score = compute_functional_score(results)
    overall = overall_assessment_status(results)
    now = datetime.now(timezone.utc).isoformat()

    return {
        "reportSchemaVersion": REPORT_SCHEMA_VERSION,
        "assessmentVersion": ASSESSMENT_VERSION,
        "assessmentId": str(uuid.uuid4()),
        "submissionId": submission["submissionId"],
        "projectId": submission["projectId"],
        "learningPackageVersion": submission["learningPackageVersion"],
        "submittedCommitSha": submission["commitSha"],
        "referenceApplicationCommit": reference_application_commit or suite.get("referenceApplicationCommit"),
        "referenceAssessmentSuiteVersion": suite.get("assessmentVersion"),
        "executionProvider": execution_provider,
        "verificationType": verification_type,
        "workflowRunId": workflow_run_id,
        "disclaimer": "Trusted assessment — scoring executed outside student-controlled report files.",
        "startedAt": submission.get("submittedAt", now),
        "completedAt": now,
        "summary": {
            **counts,
            "overallVerificationStatus": overall,
            **score,
        },
        "results": results,
    }