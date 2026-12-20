import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("retire_xcai", ROOT / "scripts/retire-xcai.py")
retirement = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retirement)


class XcaiRetirementTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.feed = self.directory / "pluginmaster.json"
        self.package = self.directory / "BossModReborn.zip"
        self.version = "7.5.6.3519"
        self.url = "https://example.org/BossModReborn.zip"
        self.repo_url = "https://example.org/dpc"
        self.entries = [
            {"InternalName": "OtherPlugin", "AssemblyVersion": "1.0.0.0", "TestingAssemblyVersion": "2.0.0.0"},
            {"InternalName": "XelsCombatAI", "AssemblyVersion": "2.53.1.0"},
            {"InternalName": "BossModReborn", "AssemblyVersion": self.version,
             "RepoUrl": self.repo_url, "DownloadLinkInstall": self.url,
             "DownloadLinkUpdate": self.url, "IsHide": False},
        ]
        self.feed.write_text(json.dumps(self.entries))
        self.write_package()

    def write_package(self, policy=retirement.POLICY, version=None):
        with zipfile.ZipFile(self.package, "w") as archive:
            archive.writestr("BossModReborn.json", json.dumps({"InternalName": "BossModReborn", "AssemblyVersion": version or self.version}))
            archive.writestr("BossModReborn.dll", b"test DLL fixture")
            if policy is not None:
                archive.writestr("XCAI-retirement.json", json.dumps(policy))

    def run_retirement(self):
        retirement.retire(self.feed, self.package, self.version, self.url, self.repo_url)

    def test_removes_only_xcai_and_is_idempotent(self):
        self.run_retirement()
        expected = [self.entries[0], self.entries[2]]
        self.assertEqual(json.loads(self.feed.read_text()), expected)
        self.run_retirement()
        self.assertEqual(json.loads(self.feed.read_text()), expected)

    def test_old_package_cannot_remove_entry(self):
        for policy in (None, {**retirement.POLICY, "mandatoryRemoval": False}):
            with self.subTest(policy=policy):
                self.write_package(policy)
                original = self.feed.read_bytes()
                with self.assertRaises(ValueError):
                    self.run_retirement()
                self.assertEqual(self.feed.read_bytes(), original)

    def test_wrong_package_version_cannot_remove_entry(self):
        self.write_package(version="7.5.6.3502")
        original = self.feed.read_bytes()
        with self.assertRaises(ValueError):
            self.run_retirement()
        self.assertEqual(self.feed.read_bytes(), original)

    def test_replacement_must_be_visible_and_already_updated(self):
        for change in (
            {"AssemblyVersion": "7.5.6.3502"}, {"IsHide": True},
            {"DownloadLinkUpdate": "https://example.org/old.zip"}, {"RepoUrl": "https://example.org/old-repo"},
        ):
            with self.subTest(change=change):
                entries = copy.deepcopy(self.entries)
                entries[2].update(change)
                self.feed.write_text(json.dumps(entries))
                original = self.feed.read_bytes()
                with self.assertRaises(ValueError):
                    self.run_retirement()
                self.assertEqual(self.feed.read_bytes(), original)

    def test_standalone_publisher_cannot_reintroduce_xcai(self):
        manifest = self.directory / "XelsCombatAI.json"
        manifest.write_text(json.dumps({"InternalName": "XelsCombatAI", "AssemblyVersion": "2.54.0.0"}))
        for mode in ("stable", "testing"):
            original = self.feed.read_bytes()
            result = subprocess.run([sys.executable, str(ROOT / "scripts/update-feed-entry.py"),
                "--feed-repo-dir", str(self.directory), "--mode", mode,
                "--manifest", str(manifest), "--download-url", self.url,
                "--assembly-version", "2.54.0.0", "--repo-url", "https://example.org/XCAI"], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("retired", result.stderr)
            self.assertEqual(self.feed.read_bytes(), original)

    def test_retired_release_assets_are_rejected_before_authentication(self):
        environment = dict(os.environ)
        environment.pop("DPC_PUBLISH_TOKEN", None)
        result = subprocess.run([sys.executable, str(ROOT / "scripts/github-publish.py"),
            "--repo", "aetherworkbench/DalamudRepo", "--tag", "XelsCombatAI-v3.2.0",
            "--title", "Retired test", "--notes", "unused.md", "--source-sha", "1" * 40,
            "--feed-dir", str(self.directory), "--internal-name", "XelsCombatAI",
            "--assembly-version", "3.2.0.0", "--api-level", "15", "--asset", "unused.zip"],
            env=environment, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("retired", result.stderr)
        self.assertNotIn("DPC_PUBLISH_TOKEN", result.stderr)


if __name__ == "__main__":
    unittest.main()
