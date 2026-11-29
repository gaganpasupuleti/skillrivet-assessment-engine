import unittest

from engine.scoring.score import compute_functional_score, overall_assessment_status


class TestScoring(unittest.TestCase):
    def test_failed_status(self):
        st = overall_assessment_status(
            [{"checkId": "a", "status": "PASS", "mandatory": True}, {"checkId": "b", "status": "FAIL", "mandatory": True}]
        )
        self.assertEqual(st, "failed")

    def test_score_percent(self):
        s = compute_functional_score(
            [{"status": "PASS", "mandatory": True}, {"status": "FAIL", "mandatory": True}]
        )
        self.assertEqual(s["functionalPercent"], 50.0)


if __name__ == "__main__":
    unittest.main()