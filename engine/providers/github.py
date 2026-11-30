"""GitHub Actions provider — dispatch, poll, artifact ingest (requires operator credentials)."""

from __future__ import annotations

import io
import json
import os
import time
from datetime import datetime
import zipfile
from pathlib import Path

from engine import ASSESSMENT_VERSION
from engine.providers.github_app_auth import resolve_github_token
from engine.providers.github_client import dispatch_workflow, fetch_bytes, get_workflow_run, list_run_artifacts, list_workflow_runs
from engine.providers.github_config import cost_limits, github_provider_ready, parse_github_url, validate_dispatch_inputs
from engine.providers.github_verify import validate_remote_report

_inflight_dispatches = 0


def provider_status() -> dict:
    base = github_provider_ready()
    lim = cost_limits()
    return {
        **base,
        "activated": base.get("ready", False),
        "costControls": lim,
        "inflightDispatches": _inflight_dispatches,
    }


def _engine_repo_parts() -> tuple[str, str, str]:
    spec = os.environ.get("SKILLRIVET_ASSESSMENT_ENGINE_REPO", "").strip()
    owner, name = spec.split("/", 1)
    ref = os.environ.get("SKILLRIVET_ASSESSMENT_ENGINE_REF", "main").strip() or "main"
    return owner, name, ref


def _workflow_file(project_id: str) -> str:
    st = github_provider_ready()
    return st["workflowFiles"][project_id]


def _expected_run_name(submission_id: str, assessment_attempt_id: str | None = None) -> str:
    """Legacy pilot runs use assess-{submissionId}; new runs include attempt identity."""
    base = f"assess-{submission_id}"
    if assessment_attempt_id:
        return f"{base}#{assessment_attempt_id}"
    return base


def _run_title(run: dict) -> str:
    return (run.get("name") or "").strip() or (run.get("display_title") or "").strip()


def _normalize_workflow_path(path: str) -> str:
    return (path or "").replace("\\", "/").lower()


def _run_matches_correlation(
    run: dict,
    *,
    submission_id: str,
    workflow_file: str,
    student_owner: str,
    student_name: str,
    commit_sha: str,
    assessment_attempt_id: str | None,
    since_iso: str | None,
) -> bool:
    expected = _expected_run_name(submission_id, assessment_attempt_id)
    title = _run_title(run)
    display = (run.get("display_title") or "").strip()
    name_ok = title == expected or display == expected
    if not name_ok:
        if assessment_attempt_id:
            return False
        legacy_only = f"assess-{submission_id}"
        legacy_ok = (title == legacy_only or display == legacy_only) and "#" not in title and "#" not in display
        if not legacy_ok:
            return False
    wf_path = _normalize_workflow_path(run.get("path") or "")
    if workflow_file.lower() not in wf_path:
        return False
    if since_iso:
        created = run.get("created_at") or ""
        if created and created < since_iso:
            return False
    _ = (student_owner, student_name, commit_sha)
    return True


def _find_correlated_run_ids(
    runs: list[dict],
    *,
    submission_id: str,
    workflow_file: str,
    student: dict,
    commit_sha: str,
    assessment_attempt_id: str | None,
    since_iso: str | None,
    max_run_id: int = 0,
    require_completed_artifact: bool = False,
    token: str | None = None,
    eng_owner: str | None = None,
    eng_repo: str | None = None,
) -> list[int]:
    artifact_exact = f"assessment-report-{submission_id}"
    owner = student["owner"]
    name = student["name"]
    sha = commit_sha.lower()
    matches: list[int] = []
    ordered = sorted(runs, key=lambda r: int(r.get("id") or 0), reverse=True)
    for run in ordered:
        rid = int(run.get("id") or 0)
        if rid <= max_run_id:
            continue
        if not _run_matches_correlation(
            run,
            submission_id=submission_id,
            workflow_file=workflow_file,
            student_owner=owner,
            student_name=name,
            commit_sha=sha,
            assessment_attempt_id=assessment_attempt_id,
            since_iso=since_iso,
        ):
            continue
        if require_completed_artifact and run.get("status") == "completed":
            if not token or not eng_owner or not eng_repo:
                continue
            try:
                arts = list_run_artifacts(token=token, engine_owner=eng_owner, engine_repo=eng_repo, run_id=rid)
                if not any((a.get("name") or "") == artifact_exact for a in arts):
                    continue
            except RuntimeError:
                continue
        matches.append(rid)
    return matches


def _pick_correlated_run(
    runs: list[dict],
    *,
    submission_id: str,
    workflow_file: str,
    student: dict,
    commit_sha: str,
    assessment_attempt_id: str | None,
    since_iso: str | None,
    max_run_id: int = 0,
    require_completed_artifact: bool = False,
    token: str | None = None,
    eng_owner: str | None = None,
    eng_repo: str | None = None,
) -> tuple[int | None, str | None]:
    """Return (run_id, error) — error set when multiple runs match."""
    ids = _find_correlated_run_ids(
        runs,
        submission_id=submission_id,
        workflow_file=workflow_file,
        student=student,
        commit_sha=commit_sha,
        assessment_attempt_id=assessment_attempt_id,
        since_iso=since_iso,
        max_run_id=max_run_id,
        require_completed_artifact=require_completed_artifact,
        token=token,
        eng_owner=eng_owner,
        eng_repo=eng_repo,
    )
    if len(ids) > 1:
        return None, "Ambiguous correlation: multiple workflow runs match this submission/attempt"
    if not ids:
        return None, None
    return ids[0], None


def correlate_workflow_run(
    submission: dict,
    *,
    wait_seconds: int = 0,
    since_iso: str | None = None,
    max_run_id: int = 0,
) -> dict:
    """Find an existing workflow run for this submission without dispatching."""
    st = github_provider_ready()
    if not st["ready"]:
        return {"ok": False, "errors": [st["reason"]]}

    errors = validate_dispatch_inputs(
        project_id=submission["projectId"],
        package_version=submission["learningPackageVersion"],
        submission_id=submission["submissionId"],
        commit_sha=submission["commitSha"],
        repo_url=submission["githubRepositoryUrl"],
    )
    if errors:
        return {"ok": False, "errors": errors}

    student = parse_github_url(submission["githubRepositoryUrl"])
    if not student:
        return {"ok": False, "errors": ["Invalid student repository URL"]}

    token = resolve_github_token()
    eng_owner, eng_repo, _ = _engine_repo_parts()
    wf = _workflow_file(submission["projectId"])
    submission_id = submission["submissionId"]
    attempt_id = (submission.get("githubAssessmentAttemptId") or submission.get("assessmentAttemptId") or "").strip() or None
    since = since_iso or submission.get("githubDispatchIntentAt") or submission.get("githubDispatchAcceptedAt")

    deadline = time.time() + max(0, int(wait_seconds))
    run_id = None
    ambiguous: str | None = None
    while True:
        runs = list_workflow_runs(token=token, engine_owner=eng_owner, engine_repo=eng_repo, per_page=30)
        run_id, ambiguous = _pick_correlated_run(
            runs,
            submission_id=submission_id,
            workflow_file=wf,
            student=student,
            commit_sha=submission["commitSha"],
            assessment_attempt_id=attempt_id,
            since_iso=since,
            max_run_id=max_run_id,
            require_completed_artifact=False,
        )
        if ambiguous:
            return {
                "ok": False,
                "errors": [ambiguous],
                "ambiguousCorrelation": True,
                "studentRepository": student["fullName"],
            }
        if run_id:
            break
        if time.time() >= deadline:
            break
        if wait_seconds <= 0:
            break
        time.sleep(3)

    if not run_id:
        return {
            "ok": True,
            "correlated": False,
            "workflowRunId": None,
            "note": "No matching workflow run visible yet (not exactly-once guaranteed).",
            "studentRepository": student["fullName"],
        }

    try:
        detail = get_workflow_run(token=token, engine_owner=eng_owner, engine_repo=eng_repo, run_id=run_id)
    except (RuntimeError, ValueError) as e:
        return {"ok": False, "errors": [f"Correlated run {run_id} failed validation: {str(e)[:300]}"]}

    detail_path = _normalize_workflow_path(detail.get("path") or "")
    if wf.lower() not in detail_path:
        return {"ok": False, "errors": ["Correlated run workflow path mismatch"]}

    return {
        "ok": True,
        "correlated": True,
        "workflowRunId": str(run_id),
        "htmlUrl": detail.get("html_url") or f"https://github.com/{eng_owner}/{eng_repo}/actions/runs/{run_id}",
        "studentRepository": student["fullName"],
        "assessmentAttemptId": attempt_id,
    }


def dispatch_assessment(submission: dict) -> dict:
    global _inflight_dispatches
    st = github_provider_ready()
    if not st["ready"]:
        return {"ok": False, "errors": [st["reason"]]}

    lim = cost_limits()
    if _inflight_dispatches >= lim["maxGithubConcurrent"]:
        return {"ok": False, "errors": ["Global GitHub concurrency limit reached — retry later."]}

    errors = validate_dispatch_inputs(
        project_id=submission["projectId"],
        package_version=submission["learningPackageVersion"],
        submission_id=submission["submissionId"],
        commit_sha=submission["commitSha"],
        repo_url=submission["githubRepositoryUrl"],
    )
    if errors:
        return {"ok": False, "errors": errors}

    student = parse_github_url(submission["githubRepositoryUrl"])
    if not student:
        return {"ok": False, "errors": ["Invalid student repository URL"]}

    token = resolve_github_token()
    eng_owner, eng_repo, ref = _engine_repo_parts()
    wf = _workflow_file(submission["projectId"])

    inputs = {
        "submission_id": submission["submissionId"],
        "project_id": submission["projectId"],
        "learning_package_version": submission["learningPackageVersion"],
        "assessment_version": ASSESSMENT_VERSION,
        "repo_owner": student["owner"],
        "repo_name": student["name"],
        "commit_sha": submission["commitSha"].lower(),
    }
    attempt_id = (submission.get("githubAssessmentAttemptId") or submission.get("assessmentAttemptId") or "").strip()
    if attempt_id:
        inputs["assessment_attempt_id"] = attempt_id

    before_runs = list_workflow_runs(token=token, engine_owner=eng_owner, engine_repo=eng_repo, per_page=30)
    max_run_id = max((int(r.get("id") or 0) for r in before_runs), default=0)
    submission_id = submission["submissionId"]
    try:
        _inflight_dispatches += 1
        dispatch_workflow(
            token=token,
            engine_owner=eng_owner,
            engine_repo=eng_repo,
            workflow_file=wf,
            ref=ref,
            inputs=inputs,
        )
    except RuntimeError as e:
        return {"ok": False, "errors": [str(e)[:400]], "ambiguousFailure": True}
    finally:
        _inflight_dispatches = max(0, _inflight_dispatches - 1)

    corr = correlate_workflow_run(
        submission,
        wait_seconds=90,
        since_iso=submission.get("githubDispatchIntentAt"),
        max_run_id=max_run_id,
    )
    if not corr.get("ok"):
        return {**corr, "dispatched": True, "ambiguousFailure": True}

    if not corr.get("workflowRunId"):
        return {
            "ok": True,
            "dispatched": True,
            "workflowRunId": None,
            "warning": "Workflow dispatched but run id not correlated yet — poll or correlate later.",
            "studentRepository": student["fullName"],
            "assessmentAttemptId": attempt_id or None,
        }

    return {
        "ok": True,
        "dispatched": True,
        "workflowRunId": corr["workflowRunId"],
        "htmlUrl": corr.get("htmlUrl"),
        "studentRepository": student["fullName"],
        "assessmentAttemptId": attempt_id or None,
    }


def poll_workflow_run(*, workflow_run_id: str) -> dict:
    st = github_provider_ready()
    if not st["ready"]:
        return {"ok": False, "errors": [st["reason"]]}
    token = resolve_github_token()
    eng_owner, eng_repo, _ = _engine_repo_parts()
    try:
        run = get_workflow_run(token=token, engine_owner=eng_owner, engine_repo=eng_repo, run_id=int(workflow_run_id))
    except (RuntimeError, ValueError) as e:
        return {"ok": False, "errors": [str(e)[:400]]}
    return {
        "ok": True,
        "status": run.get("status"),
        "conclusion": run.get("conclusion"),
        "htmlUrl": run.get("html_url"),
        "runId": str(run.get("id")),
    }


def _extract_report_from_artifact(artifact_bytes: bytes, submission_id: str) -> dict | None:
    with zipfile.ZipFile(io.BytesIO(artifact_bytes)) as zf:
        for name in zf.namelist():
            if not name.endswith(".json"):
                continue
            data = json.loads(zf.read(name).decode("utf-8"))
            if data.get("submissionId") == submission_id:
                return data
    return None


def fetch_assessment_report(*, workflow_run_id: str, submission_id: str) -> dict:
    st = github_provider_ready()
    if not st["ready"]:
        return {"ok": False, "errors": [st["reason"]]}
    token = resolve_github_token()
    eng_owner, eng_repo, _ = _engine_repo_parts()
    poll = poll_workflow_run(workflow_run_id=workflow_run_id)
    if not poll.get("ok"):
        return poll
    if poll.get("status") != "completed":
        return {"ok": False, "pending": True, "poll": poll}
    artifacts = list_run_artifacts(token=token, engine_owner=eng_owner, engine_repo=eng_repo, run_id=int(workflow_run_id))
    exact = f"assessment-report-{submission_id}"
    target = next((a for a in artifacts if (a.get("name") or "") == exact), None)
    if not target:
        return {"ok": False, "errors": ["Assessment artifact not found for submission"], "poll": poll}
    archive_url = target.get("archive_download_url")
    if not archive_url:
        return {"ok": False, "errors": ["Artifact archive URL missing"]}
    blob = fetch_bytes(archive_url, token)
    report = _extract_report_from_artifact(blob, submission_id)
    if not report:
        return {"ok": False, "errors": ["Could not parse assessment report from artifact"]}
    out = {"ok": True, "report": report, "poll": poll, "artifactId": target.get("id")}
    if poll.get("conclusion") != "success":
        out["workflowFailed"] = True
    return out


def ingest_remote_report(
    report: dict,
    *,
    submission: dict,
    workflow_run_id: str,
    student_repo_full_name: str,
) -> dict:
    attempt = (
        submission.get("githubAssessmentAttemptId") or submission.get("assessmentAttemptId") or ""
    ).strip() or None
    errors = validate_remote_report(
        report,
        submission_id=submission["submissionId"],
        project_id=submission["projectId"],
        package_version=submission["learningPackageVersion"],
        submitted_commit_sha=submission["commitSha"],
        student_repo_full_name=student_repo_full_name,
        workflow_run_id=workflow_run_id,
        expected_assessment_version=ASSESSMENT_VERSION,
        expected_assessment_attempt_id=attempt,
    )
    if errors:
        return {"ok": False, "errors": errors}
    report = {**report, "verificationType": "github-verified", "executionProvider": "github-actions"}
    return {"ok": True, "report": report}