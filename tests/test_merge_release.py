import copy
import runpy
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
verify_event = runpy.run_path(str(SCRIPTS / "verify-merge-release.py"))["verify_event"]
version = runpy.run_path(str(SCRIPTS / "catalog-release-needed.py"))["version"]


class MergeReleaseTests(unittest.TestCase):
    def setUp(self):
        self.sha = "b" * 40
        self.repo = "aetherworkbench/Tinkerbox"
        self.event = {
            "action": "closed",
            "pull_request": {
                "merged": True,
                "merge_commit_sha": self.sha,
                "base": {"ref": "main", "repo": {"full_name": self.repo}},
            },
        }

    def verify(self, event, enabled="true"):
        verify_event(event, source_sha=self.sha, repository=self.repo, automatic_stable=enabled)

    def test_exact_merge_to_main_is_accepted(self):
        self.verify(self.event)

    def test_unmerged_pull_request_and_stale_sha_are_rejected(self):
        for field, value in (("merged", False), ("merge_commit_sha", "a" * 40)):
            with self.subTest(field=field):
                event = copy.deepcopy(self.event)
                event["pull_request"][field] = value
                with self.assertRaises(ValueError):
                    self.verify(event)

    def test_other_repository_or_branch_is_rejected(self):
        event = copy.deepcopy(self.event)
        event["pull_request"]["base"]["ref"] = "pilot"
        with self.assertRaises(ValueError):
            self.verify(event)
        event["pull_request"]["base"] = {"ref": "main", "repo": {"full_name": "other/repo"}}
        with self.assertRaises(ValueError):
            self.verify(event)

    def test_disabled_enrollment_is_rejected(self):
        with self.assertRaises(ValueError):
            self.verify(self.event, enabled="false")

    def test_existing_version_is_compared_numerically(self):
        self.assertEqual(version("1.2.3"), version("1.2.3.0"))
        self.assertLess(version("7.5.8.9"), version("7.5.8.10"))
        with self.assertRaises(ValueError):
            version("7.5.8.testing")


if __name__ == "__main__":
    unittest.main()
