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

    before_runs = list_workflow_runs(token=token, engine_owner=eng_owner, engine_repo=eng_repo)
    max_run_id = max((int(r.get("id") or 0) for r in before_runs), default=0)
    submission_id = submission["submissionId"]
    dispatched_at = time.time()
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
        return {"ok": False, "errors": [str(e)[:400]]}
    finally:
        _inflight_dispatches = max(0, _inflight_dispatches - 1)

    # GitHub creates the run asynchronously — correlate by new run id or artifact name.
    deadline = time.time() + 90
    run_id = None
    artifact_prefix = f"assessment-report-{submission_id}"
    while time.time() < deadline:
        runs = list_workflow_runs(token=token, engine_owner=eng_owner, engine_repo=eng_repo, per_page=20)
        for run in runs:
            rid = int(run.get("id") or 0)
            if rid <= max_run_id:
                continue
            name = run.get("name", "")
            if submission["projectId"] not in name:
                continue
            if run.get("status") == "completed":
                try:
                    arts = list_run_artifacts(
                        token=token, engine_owner=eng_owner, engine_repo=eng_repo, run_id=rid
                    )
                    if any(artifact_prefix in (a.get("name") or "") for a in arts):
                        run_id = rid
                        break
                except RuntimeError:
                    pass
                continue
            run_id = rid
            break
        if run_id:
            break
        time.sleep(3)

    if not run_id:
        return {
            "ok": True,
            "dispatched": True,
            "workflowRunId": None,
            "warning": "Workflow dispatched but run id not correlated yet — poll submission status.",
            "studentRepository": student["fullName"],
        }

    return {
        "ok": True,
        "dispatched": True,
        "workflowRunId": str(run_id),
        "htmlUrl": f"https://github.com/{eng_owner}/{eng_repo}/actions/runs/{run_id}",
        "studentRepository": student["fullName"],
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
            if "report" not in name.lower():
                continue
            data = json.loads(zf.read(name).decode("utf-8"))
            if data.get("submissionId") == submission_id:
                return data
        for name in zf.namelist():
            if name.endswith("report.json"):
                return json.loads(zf.read(name).decode("utf-8"))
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
    target = next((a for a in artifacts if f"assessment-report-{submission_id}" in a.get("name", "")), None)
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
    errors = validate_remote_report(
        report,
        submission_id=submission["submissionId"],
        project_id=submission["projectId"],
        package_version=submission["learningPackageVersion"],
        submitted_commit_sha=submission["commitSha"],
        student_repo_full_name=student_repo_full_name,
        workflow_run_id=workflow_run_id,
        expected_assessment_version=ASSESSMENT_VERSION,
    )
    if errors:
        return {"ok": False, "errors": errors}
    report = {**report, "verificationType": "github-verified", "executionProvider": "github-actions"}
    return {"ok": True, "report": report}