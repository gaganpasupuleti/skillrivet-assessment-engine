#!/usr/bin/env python3
"""Create or verify nested Git repos for vendored student fixtures (deterministic SHAs)."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
FIXTURES = ENGINE / "student-fixtures"
MAP_PATH = ENGINE / "sandbox" / "student-source-map.json"
PINS_PATH = FIXTURES / "local-git-pins.json"

COMMIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "skillrivet-fixtures",
    "GIT_AUTHOR_EMAIL": "fixtures@skillrivet.local",
    "GIT_COMMITTER_NAME": "skillrivet-fixtures",
    "GIT_COMMITTER_EMAIL": "fixtures@skillrivet.local",
    "GIT_AUTHOR_DATE": "2024-06-01T12:00:00+00:00",
    "GIT_COMMITTER_DATE": "2024-06-01T12:00:00+00:00",
}

GITLINK_MODE = "160000"
NESTED_ATTRS = ENGINE / "student-fixtures" / "NESTED_REPO.gitattributes"


def git_run(args: list[str], cwd: Path, extra_env: dict | None = None) -> tuple[int, str, str]:
    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        # Deterministic nested-repo SHAs on CI and developer machines (ignore global/system gitconfig).
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "core.hooksPath",
        "GIT_CONFIG_VALUE_0": os.devnull,
        **COMMIT_IDENTITY,
        **(extra_env or {}),
    }
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def load_pins() -> dict[str, dict]:
    if PINS_PATH.is_file():
        raw = json.loads(PINS_PATH.read_text(encoding="utf-8"))
        return {e["fixtureKey"]: e for e in raw}
    return {}


def save_pins(entries: list[dict]) -> None:
    PINS_PATH.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")


def fixture_dirs_from_git() -> set[str]:
    """Directories recorded as gitlinks (need vendored trees + nested .git)."""
    code, out, _ = git_run(["ls-tree", "-r", "--full-name", "HEAD", "student-fixtures"], ENGINE)
    if code != 0:
        return set()
    linked: set[str] = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[1] == GITLINK_MODE:
            linked.add(parts[3].split("/", 1)[1])
    return linked


def discover_fixture_keys() -> list[str]:
    keys: list[str] = []
    for child in sorted(FIXTURES.iterdir()):
        if child.is_dir() and not child.name.startswith("_") and has_vendored_tree(child.name):
            keys.append(child.name)
    return keys


def list_fixture_keys() -> list[str]:
    pins = load_pins()
    discovered = discover_fixture_keys()
    return sorted(set(discovered) | set(pins.keys()))


def has_vendored_tree(key: str) -> bool:
    dest = FIXTURES / key
    if not dest.is_dir():
        return False
    for child in dest.iterdir():
        if child.name != ".git":
            return True
    return False


def init_nested_repo(key: str, message: str) -> str:
    repo = FIXTURES / key
    if not has_vendored_tree(key):
        raise RuntimeError(f"Missing vendored tree for {key} ({repo})")
    git_dir = repo / ".git"
    if git_dir.exists():
        shutil.rmtree(git_dir, ignore_errors=True)
    code, _, err = git_run(["init", "-b", "main"], repo)
    if code != 0:
        raise RuntimeError(f"git init failed for {key}: {err}")
    for cfg in (("core.filemode", "false"), ("core.autocrlf", "false")):
        git_run(["config", cfg[0], cfg[1]], repo)
    git_run(
        ["config", "user.name", COMMIT_IDENTITY["GIT_AUTHOR_NAME"]],
        repo,
    )
    git_run(
        ["config", "user.email", COMMIT_IDENTITY["GIT_AUTHOR_EMAIL"]],
        repo,
    )
    info_attrs = repo / ".git" / "info" / "attributes"
    info_attrs.parent.mkdir(parents=True, exist_ok=True)
    if NESTED_ATTRS.is_file():
        shutil.copyfile(NESTED_ATTRS, info_attrs)
    else:
        info_attrs.write_text("* text=auto eol=lf\n", encoding="utf-8")
    code, _, err = git_run(["add", "-A"], repo)
    if code != 0:
        raise RuntimeError(f"git add failed for {key}: {err}")
    renorm_code, _, renorm_err = git_run(["add", "--renormalize", "."], repo)
    if renorm_code != 0:
        code2, _, err2 = git_run(["add", "-A"], repo)
        if code2 != 0:
            raise RuntimeError(f"git renormalize/add failed for {key}: {renorm_err or err2}")
    code, _, err = git_run(["commit", "-m", message, "--allow-empty"], repo)
    if code != 0:
        raise RuntimeError(f"git commit failed for {key}: {err}")
    code, head, err = git_run(["rev-parse", "HEAD"], repo)
    if code != 0:
        raise RuntimeError(f"rev-parse failed for {key}: {err}")
    code, tree, err = git_run(["rev-parse", "HEAD^{tree}"], repo)
    if code != 0:
        raise RuntimeError(f"tree rev-parse failed for {key}: {err}")
    return head.lower(), tree.lower()


def verify_tree(key: str, expected_tree: str) -> list[str]:
    repo = FIXTURES / key
    if not (repo / ".git").is_dir():
        return [f"{key}: nested .git missing"]
    code, tree, err = git_run(["rev-parse", "HEAD^{tree}"], repo)
    if code != 0:
        return [f"{key}: {err or 'rev-parse HEAD^{tree} failed'}"]
    if tree.lower() != expected_tree.lower():
        return [f"{key}: tree {tree} != pinned {expected_tree}"]
    return []


def verify_commit(key: str, expected_commit: str) -> list[str]:
    if not expected_commit:
        return [f"{key}: no commitSha in local-git-pins.json"]
    repo = FIXTURES / key
    if not (repo / ".git").is_dir():
        return [f"{key}: nested .git missing"]
    code, head, err = git_run(["rev-parse", "HEAD"], repo)
    if code != 0:
        return [f"{key}: {err or 'rev-parse HEAD failed'}"]
    if head.lower() != expected_commit.lower():
        return [f"{key}: commit {head} != pinned {expected_commit}"]
    return []


def sync_map_sha(fixture_key: str, sha: str) -> None:
    if not MAP_PATH.is_file():
        return
    data = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    digest = sha.lower()
    changed = False
    for key, entry in list(data.items()):
        if entry.get("fixtureKey") != fixture_key:
            continue
        if entry.get("commitSha", "").lower() != digest:
            entry["commitSha"] = sha
            changed = True
        url = entry["githubRepositoryUrl"]
        frag = f"{url}#{digest}"
        if key != url and key != frag and "#" in key:
            del data[key]
            data[frag] = entry
            changed = True
        elif frag not in data:
            data[frag] = entry
            changed = True
    if changed:
        MAP_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def update_catalog_line(fixture_key: str, sha: str) -> None:
    catalog = FIXTURES / "FIXTURE_CATALOG.md"
    if not catalog.is_file():
        return
    text = catalog.read_text(encoding="utf-8")
    pattern = rf"(\| {re.escape(fixture_key)} \| [^|]+ \| )`[a-f0-9]{{40}}`"
    new_text, n = re.subn(pattern, rf"\1`{sha}`", text, count=1)
    if n:
        catalog.write_text(new_text, encoding="utf-8")


def ensure_all(verify_only: bool, refresh_pins: bool) -> int:
    pins = load_pins()
    errors: list[str] = []
    refreshed: list[dict] = []

    keys = list_fixture_keys()
    for key in keys:
        pin = pins.get(key, {})
        expected_tree = pin.get("treeSha", "")
        message = pin.get("commitMessage", f"Fixture {key}")
        if not has_vendored_tree(key):
            if key in fixture_dirs_from_git() or key in pins:
                errors.append(f"{key}: gitlink or pin exists but tree is empty — vendor files under student-fixtures/{key}")
            continue
        if verify_only:
            if not expected_tree:
                errors.append(f"{key}: no treeSha in local-git-pins.json")
                continue
            if not (FIXTURES / key / ".git").is_dir():
                init_nested_repo(key, message)
            errors.extend(verify_commit(key, pin.get("commitSha", "")))
            errors.extend(verify_tree(key, expected_tree))
            continue
        if refresh_pins:
            sha, tree = init_nested_repo(key, message)
            pin = {
                **pin,
                "fixtureKey": key,
                "commitSha": sha,
                "treeSha": tree,
                "commitMessage": message,
            }
            pins[key] = pin
            refreshed.append(pin)
            sync_map_sha(key, sha)
            update_catalog_line(key, sha)
            continue
        if not expected_tree:
            errors.append(f"{key}: no treeSha in local-git-pins.json")
            continue
        pin_errs = []
        if (FIXTURES / key / ".git").is_dir():
            pin_errs = verify_commit(key, pin.get("commitSha", "")) + verify_tree(key, expected_tree)
        if pin_errs or not (FIXTURES / key / ".git").is_dir():
            init_nested_repo(key, message)
            pin_errs = verify_commit(key, pin.get("commitSha", "")) + verify_tree(key, expected_tree)
        errors.extend(pin_errs)

    if refreshed:
        save_pins(sorted(pins.values(), key=lambda e: e["fixtureKey"]))

    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1
    print(f"OK: {len(keys)} fixture pin(s) verified" if verify_only else f"OK: ensured nested repos ({len(refreshed)} refreshed)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Only verify HEAD matches local-git-pins.json")
    parser.add_argument("--refresh-pins", action="store_true", help="Re-init nested repos and update pins + map")
    args = parser.parse_args()
    return ensure_all(verify_only=args.verify, refresh_pins=args.refresh_pins)


if __name__ == "__main__":
    raise SystemExit(main())