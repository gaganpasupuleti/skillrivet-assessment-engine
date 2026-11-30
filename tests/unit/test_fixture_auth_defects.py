"""Regression: good vs bad-auth student fixtures must differ in tree and auth behavior."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PINS = ROOT / "student-fixtures/local-git-pins.json"


def _pin_map() -> dict[str, dict]:
    raw = json.loads(PINS.read_text(encoding="utf-8"))
    return {e["fixtureKey"]: e for e in raw}


@pytest.mark.integration
class TestAuthFixtureDistinctness(unittest.TestCase):
    @unittest.skipUnless(PINS.is_file(), "fixture pins missing")
    def setUp(self) -> None:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/ensure_fixture_nested_repos.py"), "--verify"],
            cwd=ROOT,
            check=True,
        )
        self.pins = _pin_map()

    def test_tree_pins_good_vs_bad_auth_distinct(self) -> None:
        pairs = (
            ("PY-002-good", "PY-002-bad-auth"),
            ("JV-009-good", "JV-009-bad-auth"),
        )
        for good_key, bad_key in pairs:
            good_tree = self.pins[good_key]["treeSha"]
            bad_tree = self.pins[bad_key]["treeSha"]
            self.assertNotEqual(
                good_tree,
                bad_tree,
                f"{good_key} and {bad_key} must not share treeSha",
            )

    def test_py_auth_functional_outcome(self) -> None:
        good_svc = (
            ROOT / "student-fixtures/PY-002-good/app/inventory/services.py"
        ).read_text(encoding="utf-8")
        bad_svc = (
            ROOT / "student-fixtures/PY-002-bad-auth/app/inventory/services.py"
        ).read_text(encoding="utf-8")
        self.assertIn("check_password_hash", good_svc)
        self.assertNotIn(
            "lambda h, p: False",
            good_svc,
            "good fixture must verify passwords normally",
        )
        self.assertIn("lambda h, p: False", bad_svc)

    def test_jv_api_auth_functional_outcome(self) -> None:
        good_sec = (
            ROOT
            / "student-fixtures/JV-009-good/app/src/main/java/com/store/managementapplication/config/SecurityConfiguration.java"
        ).read_text(encoding="utf-8")
        bad_sec = (
            ROOT
            / "student-fixtures/JV-009-bad-auth/app/src/main/java/com/store/managementapplication/config/SecurityConfiguration.java"
        ).read_text(encoding="utf-8")
        good_api = good_sec.split("apiSecurityFilterChain", 1)[1].split("webSecurityFilterChain", 1)[0]
        bad_api = bad_sec.split("apiSecurityFilterChain", 1)[1].split("webSecurityFilterChain", 1)[0]
        self.assertIn(".anyRequest()\n                                .authenticated()", good_api)
        self.assertIn(".anyRequest()\n                                .permitAll()", bad_api)


if __name__ == "__main__":
    unittest.main()