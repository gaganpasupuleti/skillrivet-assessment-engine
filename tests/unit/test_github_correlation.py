from unittest import mock

from engine.providers import github as gh


def _run(name: str, rid: int, status: str = "in_progress"):
    return {
        "id": rid,
        "name": name,
        "display_title": name,
        "status": status,
        "path": ".github/workflows/assess-python.yml",
        "created_at": "2026-11-30T12:00:00Z",
    }


def test_correlates_by_exact_run_name():
    submission = {
        "submissionId": "11111111-2222-3333-4444-555555555555",
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "commitSha": "a" * 40,
        "githubRepositoryUrl": "https://github.com/org/repo",
    }
    calls = {"n": 0}

    def fake_list(**_kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return [_run("assess-other", 10)]
        return [_run(f"assess-{submission['submissionId']}", 99)]

    with (
        mock.patch.object(gh, "github_provider_ready", return_value={"ready": True}),
        mock.patch.object(gh, "cost_limits", return_value={"maxGithubConcurrent": 5}),
        mock.patch.object(gh, "validate_dispatch_inputs", return_value=[]),
        mock.patch.object(gh, "parse_github_url", return_value={"owner": "o", "name": "r", "fullName": "o/r"}),
        mock.patch.object(gh, "resolve_github_token", return_value="tok"),
        mock.patch.object(gh, "_engine_repo_parts", return_value=("eng", "repo", "main")),
        mock.patch.object(gh, "_workflow_file", return_value="assess-python.yml"),
        mock.patch.object(gh, "list_workflow_runs", side_effect=fake_list),
        mock.patch.object(gh, "dispatch_workflow"),
        mock.patch.object(gh, "list_run_artifacts", return_value=[]),
        mock.patch.object(
            gh,
            "get_workflow_run",
            return_value={"id": 99, "html_url": "https://example/99", "path": ".github/workflows/assess-python.yml"},
        ),
    ):
        out = gh.dispatch_assessment(submission)
    assert out["ok"] is True
    assert out["workflowRunId"] == "99"


def test_extract_report_rejects_wrong_submission():
    import io
    import json
    import zipfile

    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w") as zf:
        zf.writestr(
            "report.json",
            json.dumps({"submissionId": "other", "summary": {"overallVerificationStatus": "passed"}}),
        )
    assert gh._extract_report_from_artifact(bio.getvalue(), "target-sub") is None