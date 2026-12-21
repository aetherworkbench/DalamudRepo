import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class CommitReleasePolicyTests(unittest.TestCase):
    def setUp(self):
        repository = tempfile.TemporaryDirectory()
        self.addCleanup(repository.cleanup)
        self.repository = Path(repository.name)
        self.env = os.environ.copy()
        self.env.pop("GITHUB_OUTPUT", None)
        self.env.pop("FORGEJO_OUTPUT", None)
        self.run_command("git", "init", "--quiet", "--initial-branch=main")
        self.run_command("git", "config", "user.name", "DPC Test")
        self.run_command("git", "config", "user.email", "test@example.com")
        self.run_command("git", "config", "commit.gpgsign", "false")
        self.commit("feat: introduce plugin", "Plugin/Plugin.cs")
        self.run_command("git", "tag", "v1.2.3")

    def run_command(self, *args):
        return subprocess.run(
            args, cwd=self.repository, env=self.env, check=True, capture_output=True, text=True,
        ).stdout

    def commit(self, subject, path):
        file = self.repository / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(subject, encoding="utf-8")
        self.run_command("git", "add", "--", path)
        self.run_command("git", "commit", "--quiet", "-m", subject)

    def version(self, *args):
        output = self.run_command(
            sys.executable, str(SCRIPTS / "calculate-version.py"), "--mode", "release", *args,
        )
        return json.loads(output)

    def test_plain_source_commits_are_advisory_and_request_one_patch(self):
        self.commit("Avoid resetting user settings", "Plugin/Plugin.cs")
        self.commit("Refresh a translation", "Translations/en.json")
        policy = self.run_command(
            sys.executable, str(SCRIPTS / "validate-commit-messages.py"), "--range", "v1.2.3..HEAD",
        )
        self.assertIn("Avoid resetting user settings", policy)
        self.assertIn("Refresh a translation", policy)
        release = self.version()
        self.assertEqual(release["tag"], "v1.2.4")
        self.assertEqual(release["should_release"], "true")

        self.run_command("git", "tag", release["tag"])
        self.assertEqual(self.version("--resume-stable")["tag"], "v1.2.4")

    def test_plain_documentation_tests_and_ci_do_not_request_a_release(self):
        self.commit("Explain preferences", "Plugin/README.md")
        self.commit("Update the website guide", "docs/configuration.html")
        self.commit("Cover import errors", "tests/ConfigurationTests.cs")
        self.commit("Refresh workflow cache", ".github/workflows/build.yml")
        self.commit("refactor: rename a private method", "Plugin/Plugin.cs")
        self.run_command("git", "switch", "-c", "docs")
        self.commit("Update developer guide", "docs/development.md")
        self.run_command("git", "switch", "main")
        self.run_command("git", "merge", "--no-ff", "-m", "Merge documentation", "docs")

        release = self.version()
        self.assertEqual(release["tag"], "v1.2.3")
        self.assertEqual(release["should_release"], "false")

    def test_unrecognized_prefix_is_eligible_for_the_patch_fallback(self):
        self.commit("settings: preserve profiles during import", "Plugin/Plugin.cs")

        release = self.version()
        self.assertEqual(release["tag"], "v1.2.4")
        self.assertEqual(release["should_release"], "true")

    def test_conventional_bumps_take_precedence_over_the_fallback(self):
        self.commit("Update default settings", "Plugin/Plugin.cs")
        self.commit("feat: add a profile picker", "Plugin/Profiles.cs")
        self.commit("fix: retain the active profile", "Plugin/Profiles.cs")

        release = self.version()
        self.assertEqual(release["bump"], "minor")
        self.assertEqual(release["tag"], "v1.3.1")


if __name__ == "__main__":
    unittest.main()
