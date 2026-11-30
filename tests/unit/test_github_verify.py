from engine.providers.github_verify import validate_remote_report


def _base_report():
    return {
        "reportSchemaVersion": "1.0.0",
        "assessmentVersion": "1.0.0",
        "submissionId": "sub-1",
        "projectId": "PY-002",
        "learningPackageVersion": "1.0.0",
        "submittedCommitSha": "a" * 40,
        "verificationType": "github-verified",
        "executionProvider": "github-actions",
        "workflowRunId": "999",
        "studentRepository": "skillrivet-fixtures/stockflow-good",
        "results": [{"checkId": "PY002-TRUST-001", "status": "PASS"}],
        "summary": {"overallVerificationStatus": "passed"},
    }


def test_valid_remote_report():
    assert not validate_remote_report(
        _base_report(),
        submission_id="sub-1",
        project_id="PY-002",
        package_version="1.0.0",
        submitted_commit_sha="a" * 40,
        student_repo_full_name="skillrivet-fixtures/stockflow-good",
        workflow_run_id="999",
        expected_assessment_version="1.0.0",
    )


def test_reject_failed_overall():
    bad = _base_report()
    bad["summary"] = {"overallVerificationStatus": "failed"}
    errs = validate_remote_report(
        bad,
        submission_id="sub-1",
        project_id="PY-002",
        package_version="1.0.0",
        submitted_commit_sha="a" * 40,
        student_repo_full_name="skillrivet-fixtures/stockflow-good",
        workflow_run_id="999",
        expected_assessment_version="1.0.0",
    )
    assert any("overallVerificationStatus" in e for e in errs)


def test_reject_submission_mismatch():
    bad = _base_report()
    bad["submissionId"] = "other-sub"
    errs = validate_remote_report(
        bad,
        submission_id="sub-1",
        project_id="PY-002",
        package_version="1.0.0",
        submitted_commit_sha="a" * 40,
        student_repo_full_name="skillrivet-fixtures/stockflow-good",
        workflow_run_id="999",
        expected_assessment_version="1.0.0",
    )
    assert any("submissionId" in e for e in errs)


def test_reject_workflow_run_mismatch():
    bad = _base_report()
    bad["workflowRunId"] = "111"
    errs = validate_remote_report(
        bad,
        submission_id="sub-1",
        project_id="PY-002",
        package_version="1.0.0",
        submitted_commit_sha="a" * 40,
        student_repo_full_name="skillrivet-fixtures/stockflow-good",
        workflow_run_id="999",
        expected_assessment_version="1.0.0",
    )
    assert any("workflowRunId" in e for e in errs)


def test_reject_sha_mismatch():
    bad = _base_report()
    bad["submittedCommitSha"] = "b" * 40
    errs = validate_remote_report(
        bad,
        submission_id="sub-1",
        project_id="PY-002",
        package_version="1.0.0",
        submitted_commit_sha="a" * 40,
        student_repo_full_name="skillrivet-fixtures/stockflow-good",
        workflow_run_id="999",
        expected_assessment_version="1.0.0",
    )
    assert any("submittedCommitSha" in e for e in errs)