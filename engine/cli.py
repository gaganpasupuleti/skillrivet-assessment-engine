"""CLI: assess local fixture or source directory."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from engine.execution.runner import run_suite
from engine.reporting.build import build_report, load_suite
from engine.submission.validate import validate_submission


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _suite_path(project_id: str, version: str) -> Path:
    ver = version if version.startswith("v") else f"v{version}"
    return _repo_root() / "assessments" / project_id / ver / "suite.json"


def _fixtures() -> dict:
    path = _repo_root() / "sandbox" / "fixtures.json"
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="SkillRivet trusted assessment")
    p.add_argument("--project-id", required=True)
    p.add_argument("--package-version", default="1.0.0")
    p.add_argument("--source-root", help="Absolute path to student/reference tree")
    p.add_argument("--fixture", help="Named fixture from sandbox/fixtures.json")
    p.add_argument("--submission-json", help="Path to submission record JSON")
    p.add_argument("--output", help="Write assessment report JSON here")
    p.add_argument("--provider", default="local", choices=("local", "submitted-source", "github-actions"))
    p.add_argument("--verification-type", default="submitted-source")
    args = p.parse_args(argv)

    suite = load_suite(_suite_path(args.project_id, args.package_version))
    source = args.source_root
    if args.fixture:
        fixtures = _fixtures()
        entry = fixtures.get(args.fixture)
        if not entry:
            print(f"Unknown fixture: {args.fixture}", file=sys.stderr)
            return 2
        factory = Path(entry.get("factoryRoot", _repo_root().parents[0]))
        source = str((factory / entry["sourceRoot"]).resolve())

    if not source:
        print("Provide --source-root or --fixture", file=sys.stderr)
        return 2

    submission = {
        "submissionId": "cli-manual",
        "projectId": args.project_id,
        "learningPackageVersion": args.package_version,
        "commitSha": "0" * 40,
        "githubRepositoryUrl": "https://github.com/local/fixture",
    }
    if args.submission_json:
        submission = json.loads(Path(args.submission_json).read_text(encoding="utf-8"))

    errs = validate_submission(submission)
    if errs:
        print("Invalid submission:", "; ".join(errs), file=sys.stderr)
        return 2

    results = run_suite(suite, Path(source))
    report = build_report(
        submission=submission,
        suite=suite,
        results=results,
        execution_provider=args.provider,
        verification_type=args.verification_type,
        reference_application_commit=suite.get("referenceApplicationCommit"),
    )
    out = json.dumps(report, indent=2)
    if args.output:
        Path(args.output).write_text(out + "\n", encoding="utf-8")
    else:
        print(out)
    print(f"Overall: {report['summary']['overallVerificationStatus']}", file=sys.stderr)
    return 0 if report["summary"]["overallVerificationStatus"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())