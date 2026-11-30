"""Subprocess-friendly GitHub provider CLI for the platform server."""

from __future__ import annotations

import json
import sys

from engine.providers import github as gh


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print(
            "usage: status | dispatch <json> | correlate <json> | poll <run_id> | fetch <run_id> <submission_id> | ingest <json>",
            file=sys.stderr,
        )
        return 2
    cmd = args[0]
    if cmd == "status":
        print(json.dumps(gh.provider_status()))
        return 0
    if cmd == "dispatch":
        payload = json.loads(args[1])
        print(json.dumps(gh.dispatch_assessment(payload)))
        return 0
    if cmd == "correlate":
        payload = json.loads(args[1])
        sub = payload.get("submission") or payload
        wait = int(payload.get("waitSeconds") or payload.get("wait_seconds") or 0)
        since = payload.get("since") or payload.get("sinceIso") or payload.get("since_iso")
        max_rid = int(payload.get("maxRunId") or payload.get("max_run_id") or 0)
        print(json.dumps(gh.correlate_workflow_run(sub, wait_seconds=wait, since_iso=since, max_run_id=max_rid)))
        return 0
    if cmd == "poll":
        print(json.dumps(gh.poll_workflow_run(workflow_run_id=args[1])))
        return 0
    if cmd == "fetch":
        print(json.dumps(gh.fetch_assessment_report(workflow_run_id=args[1], submission_id=args[2])))
        return 0
    if cmd == "ingest":
        blob = json.loads(args[1])
        print(json.dumps(gh.ingest_remote_report(blob["report"], submission=blob["submission"], workflow_run_id=blob["workflowRunId"], student_repo_full_name=blob["studentRepository"])))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())