"""Submission field validation (no network)."""

from __future__ import annotations

import re
from urllib.parse import urlparse

GITHUB_REPO = re.compile(
    r"^https://github\.com/(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+?)(?:\.git)?/?$"
)
SHA = re.compile(r"^[a-f0-9]{40}$", re.I)
SHORT_SHA = re.compile(r"^[a-f0-9]{7,40}$", re.I)
SUPPORTED_PROJECTS = frozenset({"PY-002", "JV-009"})
PACKAGE_VERSIONS = frozenset({"1.0.0"})


def normalize_github_url(url: str) -> str | None:
    url = (url or "").strip()
    if "@" in urlparse(url).netloc:
        return None
    m = GITHUB_REPO.match(url)
    if not m:
        return None
    return f"https://github.com/{m.group('owner')}/{m.group('repo')}"


def validate_submission(payload: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["Submission must be a JSON object"]
    pid = payload.get("projectId")
    if pid not in SUPPORTED_PROJECTS:
        errors.append("Unsupported projectId")
    if payload.get("learningPackageVersion") not in PACKAGE_VERSIONS:
        errors.append("learningPackageVersion must be 1.0.0")
    url = normalize_github_url(str(payload.get("githubRepositoryUrl") or ""))
    if not url:
        errors.append("Invalid GitHub repository URL")
    sha = str(payload.get("commitSha") or "").strip().lower()
    if not SHORT_SHA.match(sha):
        errors.append("commitSha must be 7–40 hex characters")
    if sha and len(sha) < 40 and not SHORT_SHA.match(sha):
        errors.append("commitSha format invalid")
    mode = payload.get("learningMode")
    if mode and mode not in {"independent", "guided", "ready-to-run"}:
        errors.append("Invalid learningMode")
    return errors


def expand_sha(short_or_full: str) -> str:
    s = short_or_full.strip().lower()
    if SHA.match(s):
        return s
    return s