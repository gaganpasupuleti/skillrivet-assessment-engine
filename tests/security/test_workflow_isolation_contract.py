"""Static contract: acquisition holds credentials; trusted-assess uses docker isolation."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def _sections(text: str):
    acquire = text.split("acquire-student-source:")[1].split("trusted-assess:")[0]
    assess = text.split("trusted-assess:")[1]
    return acquire, assess


def test_python_workflow_isolation_contract():
    text = (WORKFLOWS / "assess-python.yml").read_text(encoding="utf-8")
    assert "run-name: assess-${{ inputs.submission_id }}" in text
    assert "assessment_attempt_id" in text
    acquire, assess = _sections(text)
    assert "create-github-app-token" in acquire
    assert "private-key" in acquire
    assert "create-github-app-token" not in assess
    assert "private-key" not in assess
    assert "docker run" in assess
    assert "student-source.tar.gz" in acquire


def test_java_workflow_isolation_contract():
    text = (WORKFLOWS / "assess-java.yml").read_text(encoding="utf-8")
    acquire, assess = _sections(text)
    assert "create-github-app-token" in acquire
    assert "docker run" in assess