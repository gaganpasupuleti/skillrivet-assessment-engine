"""Validate trusted remote assessment artifacts before accepting github-verified status."""

from __future__ import annotations

import re

FULL_SHA = re.compile(r"^[a-f0-9]{40}$")
ALLOWED_VERIFICATION = frozenset({"github-verified"})
ALLOWED_PROVIDERS = frozenset({"github-actions"})


def validate_remote_report(
    report: dict,
    *,
    submission_id: str,
    project_id: str,
    package_version: str,
    submitted_commit_sha: str,
    student_repo_full_name: str,
    workflow_run_id: str | None,
    expected_assessment_version: str,
    expected_assessment_attempt_id: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if report.get("reportSchemaVersion") != "1.0.0":
        errors.append("Invalid reportSchemaVersion")
    if report.get("assessmentVersion") != expected_assessment_version:
        errors.append("assessmentVersion mismatch")
    if report.get("submissionId") != submission_id:
        errors.append("submissionId mismatch")
    if report.get("projectId") != project_id:
        errors.append("projectId mismatch")
    if report.get("learningPackageVersion") != package_version:
        errors.append("learningPackageVersion mismatch")
    if report.get("verificationType") not in ALLOWED_VERIFICATION:
        errors.append("verificationType must be github-verified")
    if report.get("executionProvider") not in ALLOWED_PROVIDERS:
        errors.append("executionProvider must be github-actions")
    sub = str(report.get("submittedCommitSha", "")).lower()
    if not FULL_SHA.match(sub):
        errors.append("submittedCommitSha missing")
    elif sub != submitted_commit_sha.lower():
        errors.append("submittedCommitSha does not match submission")
    if report.get("studentRepository") and report["studentRepository"] != student_repo_full_name:
        errors.append("studentRepository mismatch")
    if workflow_run_id and str(report.get("workflowRunId")) != str(workflow_run_id):
        errors.append("workflowRunId mismatch")
    wf = report.get("workflowRunId")
    if not wf:
        errors.append("workflowRunId required for github-verified")
    report_attempt = (report.get("assessmentAttemptId") or report.get("githubAssessmentAttemptId") or "").strip() or None
    if expected_assessment_attempt_id:
        if not report_attempt:
            errors.append("assessmentAttemptId required on report for this submission attempt")
        elif report_attempt != expected_assessment_attempt_id:
            errors.append("assessmentAttemptId mismatch")
    elif report_attempt:
        errors.append("unexpected assessmentAttemptId on legacy submission report")
    if not isinstance(report.get("results"), list):
        errors.append("results missing")
    overall = (report.get("summary") or {}).get("overallVerificationStatus")
    if overall != "passed":
        errors.append("github-verified requires overallVerificationStatus passed")
    blob = str(report)
    if len(blob) > 900_000:
        errors.append("report too large")
    if "<script" in blob.lower():
        errors.append("rejected script content")
    return errors