import json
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
        m = json.loads(MAP.read_text(encoding="utf-8"))
        url = "https://github.com/skillrivet-fixtures/stockflow-good"
        entry = m[url]
        r = acquire_submission_source(
            github_repository_url=url,
            commit_sha=entry["commitSha"],
            project_id="PY-002",
        )
        self.assertTrue(r["ok"], r.get("errors"))
        self.assertEqual(r["resolvedSha"], entry["commitSha"])


if __name__ == "__main__":
    unittest.main()