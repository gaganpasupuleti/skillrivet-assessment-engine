from unittest import mock

from engine.providers import github as gh


def _run(name: str, rid: int, path: str = ".github/workflows/assess-python.yml"):
    return {"id": rid, "name": name, "display_title": name, "status": "in_progress", "path": path, "created_at": "2026-11-30T12:00:00Z"}


def test_correlate_without_dispatch():
    submission = {
        "submissionId": "11111111-2222-3333-4444-555555555555",
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "commitSha": "a" * 40,
        "githubRepositoryUrl": "https://github.com/org/repo",
        "githubAssessmentAttemptId": "attempt-abc",
        "githubDispatchIntentAt": "2026-11-30T11:59:00Z",
    }

    attempt = submission["githubAssessmentAttemptId"]
    runs = [
        _run("assess-other", 10),
        _run(f"assess-{submission['submissionId']}#{attempt}", 77),
    ]

    with (
        mock.patch.object(gh, "github_provider_ready", return_value={"ready": True, "workflowFiles": {"PY-002": "assess-python.yml"}}),
        mock.patch.object(gh, "validate_dispatch_inputs", return_value=[]),
        mock.patch.object(gh, "parse_github_url", return_value={"owner": "o", "name": "r", "fullName": "o/r"}),
        mock.patch.object(gh, "resolve_github_token", return_value="tok"),
        mock.patch.object(gh, "_engine_repo_parts", return_value=("eng", "repo", "main")),
        mock.patch.object(gh, "_workflow_file", return_value="assess-python.yml"),
        mock.patch.object(gh, "list_workflow_runs", return_value=runs),
        mock.patch.object(gh, "get_workflow_run", return_value={"id": 77, "html_url": "https://example/77", "path": ".github/workflows/assess-python.yml"}),
    ):
        out = gh.correlate_workflow_run(submission, wait_seconds=0)

    assert out["ok"] is True
    assert out["correlated"] is True
    assert out["workflowRunId"] == "77"