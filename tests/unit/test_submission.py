import unittest

from engine.submission.validate import normalize_github_url, validate_submission


class TestSubmission(unittest.TestCase):
    def test_github_url(self):
        self.assertEqual(
            normalize_github_url("https://github.com/acme/stockflow.git"),
            "https://github.com/acme/stockflow",
        )
        self.assertIsNone(normalize_github_url("https://evil.com/x"))

    def test_reject_bad_sha(self):
        errs = validate_submission(
            {
                "projectId": "PY-002",
                "learningPackageVersion": "1.0.0",
                "githubRepositoryUrl": "https://github.com/a/b",
                "commitSha": "not-hex",
            }
        )
        self.assertTrue(errs)


if __name__ == "__main__":
    unittest.main()