import json
import sys
import unittest

import pytest
from pathlib import Path

from engine.acquisition.acquire import acquire_submission_source
from engine.submission.validate import normalize_github_url

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "sandbox" / "student-source-map.json"


class TestAcquire(unittest.TestCase):
    def test_url_normalize(self):
        self.assertEqual(
            normalize_github_url("https://github.com/skillrivet-fixtures/stockflow-good.git/"),
            "https://github.com/skillrivet-fixtures/stockflow-good",
        )

    @pytest.mark.acquisition
    def test_unknown_mapping(self):
        r = acquire_submission_source(
            github_repository_url="https://github.com/x/y",
            commit_sha="a" * 40,
            project_id="PY-002",
        )
        self.assertFalse(r["ok"])


@pytest.mark.integration
class TestAcquirePinnedFixture(unittest.TestCase):
    @unittest.skipUnless(MAP.is_file(), "student fixtures not built")
    def test_good_fixture_sha(self):
        import subprocess

        subprocess.run(
            [sys.executable, str(ROOT / "scripts/ensure_fixture_nested_repos.py"), "--verify"],
            cwd=ROOT,
            check=True,
        )
        m = json.loads(MAP.read_text(encoding="utf-8"))
        url = "https://github.com/skillrivet-fixtures/stockflow-good"
        fixture_repo = ROOT / "student-fixtures" / "PY-002-good"
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=fixture_repo,
            text=True,
        ).strip()
        r = acquire_submission_source(
            github_repository_url=url,
            commit_sha=head,
            project_id="PY-002",
        )
        self.assertTrue(r["ok"], r.get("errors"))
        self.assertEqual(r["resolvedSha"], head)
        pins = json.loads((ROOT / "student-fixtures/local-git-pins.json").read_text(encoding="utf-8"))
        good_pin = next(p for p in pins if p["fixtureKey"] == "PY-002-good")
        tree = subprocess.check_output(
            ["git", "rev-parse", f"{head}^{{tree}}"],
            cwd=fixture_repo,
            text=True,
        ).strip()
        self.assertEqual(tree, good_pin["treeSha"])


if __name__ == "__main__":
    unittest.main()