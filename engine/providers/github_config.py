"""GitHub provider configuration — placeholders only in repo; secrets on server host."""

from __future__ import annotations

import os
import re

OWNER_REPO = re.compile(r"^[\w.-]+$")
FULL_SHA = re.compile(r"^[a-f0-9]{40}$")
HTTPS_REPO = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+)/?$")


def _flag(name: str) -> bool:
    return os.environ.get(name, "").strip() == "1"


def assessment_disabled() -> tuple[bool, str]:
    if _flag("SKILLRIVET_ASSESSMENT_DISABLED"):
        return True, "Remote assessment disabled by operator (SKILLRIVET_ASSESSMENT_DISABLED=1)."
    return False, ""


def github_provider_ready() -> dict:
    disabled, why = assessment_disabled()
    if disabled:
        return {"ready": False, "reason": why, "mode": "disabled"}
    if not _flag("SKILLRIVET_GITHUB_DISPATCH"):
        return {
            "ready": False,
            "reason": "SKILLRIVET_GITHUB_DISPATCH not enabled — remote workflows remain off by default.",
            "mode": "local-only",
        }
    from engine.providers.github_app_auth import resolve_github_token

    token = resolve_github_token()
    has_app = bool(os.environ.get("SKILLRIVET_GITHUB_APP_ID", "").strip())
    if not token:
        return {
            "ready": False,
            "reason": "GitHub credentials missing — configure App (SKILLRIVET_GITHUB_APP_ID + installation) or server-only SKILLRIVET_GITHUB_APP_TOKEN.",
            "mode": "unconfigured",
            "appConfigured": has_app,
        }
    engine_repo = os.environ.get("SKILLRIVET_ASSESSMENT_ENGINE_REPO", "").strip()
    if not engine_repo or "/" not in engine_repo:
        return {
            "ready": False,
            "reason": "SKILLRIVET_ASSESSMENT_ENGINE_REPO must be owner/repo for trusted workflows.",
            "mode": "unconfigured",
        }
    return {
        "ready": True,
        "reason": "Ready for authorized workflow dispatch (operator must publish workflows first).",
        "mode": "github-actions",
        "engineRepo": engine_repo,
        "workflowFiles": {
            "PY-002": os.environ.get("SKILLRIVET_WORKFLOW_PY", "assess-python.yml"),
            "JV-009": os.environ.get("SKILLRIVET_WORKFLOW_JV", "assess-java.yml"),
        },
        "dockerIsolationRecommended": _flag("SKILLRIVET_DOCKER_ISOLATION"),
    }


def parse_github_url(url: str) -> dict | None:
    url = url.replace(".git", "").rstrip("/")
    if "@" in url:
        return None
    m = HTTPS_REPO.match(url)
    if not m:
        return None
    owner, name = m.group(1), m.group(2)
    if not OWNER_REPO.match(owner) or not OWNER_REPO.match(name):
        return None
    return {"owner": owner, "name": name, "fullName": f"{owner}/{name}"}


def validate_dispatch_inputs(*, project_id: str, package_version: str, submission_id: str, commit_sha: str, repo_url: str) -> list[str]:
    errors: list[str] = []
    if project_id not in ("PY-002", "JV-009"):
        errors.append("Invalid projectId")
    if package_version != "1.0.0":
        errors.append("learningPackageVersion must be 1.0.0")
    if not submission_id or len(submission_id) > 80:
        errors.append("Invalid submission_id")
    sha = commit_sha.lower()
    if not FULL_SHA.match(sha):
        errors.append("commit_sha must be 40 hex characters")
    if parse_github_url(repo_url) is None:
        errors.append("Invalid student repository URL")
    return errors


def cost_limits() -> dict:
    return {
        "cooldownSeconds": int(os.environ.get("SKILLRIVET_SUBMISSION_COOLDOWN_SEC", "60")),
        "maxSubmissionsPerStudentHour": int(os.environ.get("SKILLRIVET_MAX_SUBMISSIONS_PER_HOUR", "12")),
        "maxGithubConcurrent": int(os.environ.get("SKILLRIVET_GITHUB_MAX_CONCURRENT", "2")),
        "pollTimeoutSeconds": int(os.environ.get("SKILLRIVET_GITHUB_POLL_TIMEOUT_SEC", "2400")),
        "artifactRetentionDays": int(os.environ.get("SKILLRIVET_ARTIFACT_RETENTION_DAYS", "14")),
    }