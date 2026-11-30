# Engine CI scope (PR #1, phase 10D.3)

This pull request is limited to **continuous integration** and **student fixture vendoring** for the assessment engine test harness.

## In scope

| Area | Paths |
| --- | --- |
| GitHub Actions workflow | `.github/workflows/ci.yml` |
| Test deps & markers | `requirements-test.txt`, `pytest.ini` |
| Fixture integrity | `scripts/ensure_fixture_nested_repos.py`, `student-fixtures/local-git-pins.json`, vendored trees under `student-fixtures/` |
| Fixture factory (offline rebuild) | `scripts/build_student_fixtures.py` |
| Sandbox catalogue | `sandbox/student-source-map.json`, `student-fixtures/manifest.json`, `student-fixtures/FIXTURE_CATALOG.md` |
| Engine unit / integration tests | `tests/unit/`, `tests/security/` |

## Out of scope (unchanged on `main`)

- Production assessment runner orchestration under `engine/` (acquire/validate beyond fixture tests)
- Railway deploy and platform runtime configuration

## Fixture vendoring policy

- **Cross-platform trees:** Windows CRLF in the working tree was the root cause of local `treeSha` verify failures vs Linux CI pins. Each nested repo gets `NESTED_REPO.gitattributes` (`eol=lf`) and `git add --renormalize`; engine root `.gitattributes` sets `student-fixtures/** text=auto eol=lf`. Run `python scripts/ensure_fixture_nested_repos.py` (no flags) to re-init nested repos after checkout on Windows.
- Nested `.git` directories are created at CI/runtime by `ensure_fixture_nested_repos.py`, not committed.
- Pins in `local-git-pins.json` record **commitSha** and **treeSha**; `--verify` fails loudly on mismatch (no silent pin updates).
- `PY-002-good` / `PY-002-bad-auth` and `JV-009-good` / `JV-009-bad-auth` must remain **tree-distinct** with canonical auth defects (broken password verifier vs disabled API auth).
- Vendored trees are sanitized: no `.idea/` IDE metadata, no `http-requests-log.http`, no `.env` / `http-client.private.env.json`.

## Merge gates

- Green GitHub Actions on this branch
- Operator merge to `main` (no production deploy from this repo branch)