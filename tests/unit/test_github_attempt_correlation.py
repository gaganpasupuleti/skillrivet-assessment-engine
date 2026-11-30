from unittest import mock

from engine.providers import github as gh
from engine.providers.github_verify import validate_remote_report


def _run(name: str, rid: int, path: str = ".github/workflows/assess-python.yml"):
    return {
        "id": rid,
        "name": name,
        "display_title": name,
        "status": "in_progress",
        "path": path,
        "created_at": "2026-11-30T12:00:00Z",
    }


SUB = "11111111-2222-3333-4444-555555555555"
ATTEMPT_A = "aaaa1111-bbbb-2222-cccc-333333333333"
ATTEMPT_B = "bbbb2222-cccc-3333-dddd-444444444444"


def test_attempt_correlation_rejects_wrong_attempt_run():
    submission = {
        "submissionId": SUB,
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "commitSha": "a" * 40,
        "githubRepositoryUrl": "https://github.com/org/repo",
        "githubAssessmentAttemptId": ATTEMPT_A,
    }
    wrong_name = f"assess-{SUB}#{ATTEMPT_B}"
    with (
        mock.patch.object(gh, "github_provider_ready", return_value={"ready": True, "workflowFiles": {"PY-002": "assess-python.yml"}}),
        mock.patch.object(gh, "validate_dispatch_inputs", return_value=[]),
        mock.patch.object(gh, "parse_github_url", return_value={"owner": "o", "name": "r", "fullName": "o/r"}),
        mock.patch.object(gh, "resolve_github_token", return_value="tok"),
        mock.patch.object(gh, "_engine_repo_parts", return_value=("eng", "repo", "main")),
        mock.patch.object(gh, "_workflow_file", return_value="assess-python.yml"),
        mock.patch.object(gh, "list_workflow_runs", return_value=[_run(wrong_name, 50)]),
    ):
        out = gh.correlate_workflow_run(submission, wait_seconds=0)
    assert out["ok"] is True
    assert out.get("correlated") is False


def test_attempt_correlation_matches_exact_attempt():
    submission = {
        "submissionId": SUB,
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "commitSha": "a" * 40,
        "githubRepositoryUrl": "https://github.com/org/repo",
        "githubAssessmentAttemptId": ATTEMPT_A,
    }
    right_name = f"assess-{SUB}#{ATTEMPT_A}"
    with (
        mock.patch.object(gh, "github_provider_ready", return_value={"ready": True, "workflowFiles": {"PY-002": "assess-python.yml"}}),
        mock.patch.object(gh, "validate_dispatch_inputs", return_value=[]),
        mock.patch.object(gh, "parse_github_url", return_value={"owner": "o", "name": "r", "fullName": "o/r"}),
        mock.patch.object(gh, "resolve_github_token", return_value="tok"),
        mock.patch.object(gh, "_engine_repo_parts", return_value=("eng", "repo", "main")),
        mock.patch.object(gh, "_workflow_file", return_value="assess-python.yml"),
        mock.patch.object(gh, "list_workflow_runs", return_value=[_run(right_name, 88)]),
        mock.patch.object(
            gh,
            "get_workflow_run",
            return_value={"id": 88, "html_url": "https://example/88", "path": ".github/workflows/assess-python.yml"},
        ),
    ):
        out = gh.correlate_workflow_run(submission, wait_seconds=0)
    assert out["correlated"] is True
    assert out["workflowRunId"] == "88"


def test_legacy_submission_ignores_attempt_suffixed_runs():
    submission = {
        "submissionId": SUB,
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "commitSha": "a" * 40,
        "githubRepositoryUrl": "https://github.com/org/repo",
    }
    legacy = f"assess-{SUB}"
    attempt_run = f"assess-{SUB}#{ATTEMPT_A}"
    with (
        mock.patch.object(gh, "github_provider_ready", return_value={"ready": True, "workflowFiles": {"PY-002": "assess-python.yml"}}),
        mock.patch.object(gh, "validate_dispatch_inputs", return_value=[]),
        mock.patch.object(gh, "parse_github_url", return_value={"owner": "o", "name": "r", "fullName": "o/r"}),
        mock.patch.object(gh, "resolve_github_token", return_value="tok"),
        mock.patch.object(gh, "_engine_repo_parts", return_value=("eng", "repo", "main")),
        mock.patch.object(gh, "_workflow_file", return_value="assess-python.yml"),
        mock.patch.object(gh, "list_workflow_runs", return_value=[_run(attempt_run, 40), _run(legacy, 41)]),
        mock.patch.object(
            gh,
            "get_workflow_run",
            return_value={"id": 41, "html_url": "https://example/41", "path": ".github/workflows/assess-python.yml"},
        ),
    ):
        out = gh.correlate_workflow_run(submission, wait_seconds=0)
    assert out["workflowRunId"] == "41"


def test_ambiguous_multiple_matching_runs():
    submission = {
        "submissionId": SUB,
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "commitSha": "a" * 40,
        "githubRepositoryUrl": "https://github.com/org/repo",
        "githubAssessmentAttemptId": ATTEMPT_A,
    }
    name = f"assess-{SUB}#{ATTEMPT_A}"
    with (
        mock.patch.object(gh, "github_provider_ready", return_value={"ready": True, "workflowFiles": {"PY-002": "assess-python.yml"}}),
        mock.patch.object(gh, "validate_dispatch_inputs", return_value=[]),
        mock.patch.object(gh, "parse_github_url", return_value={"owner": "o", "name": "r", "fullName": "o/r"}),
        mock.patch.object(gh, "resolve_github_token", return_value="tok"),
        mock.patch.object(gh, "_engine_repo_parts", return_value=("eng", "repo", "main")),
        mock.patch.object(gh, "_workflow_file", return_value="assess-python.yml"),
        mock.patch.object(gh, "list_workflow_runs", return_value=[_run(name, 60), _run(name, 61)]),
    ):
        out = gh.correlate_workflow_run(submission, wait_seconds=0)
    assert out["ok"] is False
    assert out.get("ambiguousCorrelation")


def test_ingest_rejects_attempt_mismatch():
    report = {
        "reportSchemaVersion": "1.0.0",
        "assessmentVersion": "1.0.0",
        "submissionId": SUB,
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "submittedCommitSha": "a" * 40,
        "verificationType": "github-verified",
        "executionProvider": "github-actions",
        "workflowRunId": "1",
        "studentRepository": "o/r",
        "assessmentAttemptId": ATTEMPT_B,
        "results": [{"checkId": "X", "status": "PASS"}],
        "summary": {"overallVerificationStatus": "passed"},
    }
    errs = validate_remote_report(
        report,
        submission_id=SUB,
        project_id="PY-002",
        package_version="1.0.0",
        submitted_commit_sha="a" * 40,
        student_repo_full_name="o/r",
        workflow_run_id="1",
        expected_assessment_version="1.0.0",
        expected_assessment_attempt_id=ATTEMPT_A,
    )
    assert any("assessmentAttemptId mismatch" in e for e in errs)


def test_ingest_legacy_without_attempt_on_report():
    report = {
        "reportSchemaVersion": "1.0.0",
        "assessmentVersion": "1.0.0",
        "submissionId": SUB,
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "submittedCommitSha": "a" * 40,
        "verificationType": "github-verified",
        "executionProvider": "github-actions",
        "workflowRunId": "1",
        "studentRepository": "o/r",
        "results": [{"checkId": "X", "status": "PASS"}],
        "summary": {"overallVerificationStatus": "passed"},
    }
    assert not validate_remote_report(
        report,
        submission_id=SUB,
        project_id="PY-002",
        package_version="1.0.0",
        submitted_commit_sha="a" * 40,
        student_repo_full_name="o/r",
        workflow_run_id="1",
        expected_assessment_version="1.0.0",
        expected_assessment_attempt_id=None,
    )