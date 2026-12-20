import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


UPDATE_FEED = Path(__file__).resolve().parents[1] / "scripts/update-feed-entry.py"


class UpdateFeedEntryTests(unittest.TestCase):
    def test_metadata_mode_rebrands_only_known_plugins_and_preserves_release_fields(self):
        names = {
            "BossModReborn": "xBMR",
            "DoHSkillMaster": "DoH SkillMaster",
            "Tinkerbox": "Tinkerbox",
            "TwistOfFayte": "Twist of Fayte",
            "XelsTweaks": "Tweaks",
        }
        repo_url = "https://example.test/dpc"
        entries = [
            {
                "InternalName": internal_name,
                "Name": "Old name",
                "Author": "Old author",
                "Description": "Old description",
                "Punchline": "Old punchline",
                "RepoUrl": "https://example.test/old-repo",
                "AssemblyVersion": "1.2.3.0",
                "DalamudApiLevel": 15,
                "TestingAssemblyVersion": "1.3.0.1",
                "TestingDalamudApiLevel": 16,
                "DownloadLinkInstall": "https://example.test/stable.zip",
                "DownloadLinkUpdate": "https://example.test/update.zip",
                "DownloadLinkTesting": "https://example.test/testing.zip",
                "ImageUrls": ["https://example.test/legacy-image.png"],
                "LastUpdate": 123,
                "IsHide": False,
            }
            for internal_name in ["OtherPlugin", *names]
        ]
        with tempfile.TemporaryDirectory() as temporary_directory:
            feed = Path(temporary_directory) / "pluginmaster.json"
            feed.write_text(json.dumps(entries), encoding="utf-8")
            command = [
                sys.executable, str(UPDATE_FEED), "--feed-repo-dir", temporary_directory,
                "--mode", "metadata", "--dpc-repo-url", repo_url,
            ]
            subprocess.run(command, check=True, capture_output=True, text=True)
            first_result = feed.read_text(encoding="utf-8")
            subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertEqual(feed.read_text(encoding="utf-8"), first_result)

        other_entry, *branded = json.loads(first_result)
        self.assertEqual(other_entry, entries[0])
        for previous, current in zip(entries[1:], branded, strict=True):
            internal_name = previous["InternalName"]
            with self.subTest(internal_name=internal_name):
                self.assertEqual(current["Name"], names[internal_name])
                self.assertEqual(current["Author"], "DPC")
                self.assertEqual(current["RepoUrl"], repo_url)
                branding_fields = {"Author", "Name", "Description", "Punchline", "RepoUrl"}
                if internal_name == "BossModReborn":
                    self.assertEqual(current["ImageUrls"], [])
                    branding_fields.add("ImageUrls")
                self.assertEqual(
                    {key: value for key, value in current.items() if key not in branding_fields},
                    {key: value for key, value in previous.items() if key not in branding_fields},
                )

    def test_stable_release_uses_dpc_branding_after_merging_source_manifest(self):
        manifest_data = {
            "InternalName": "BossModReborn",
            "Name": "Source name",
            "Author": "Source author",
            "Description": "Source description",
            "Punchline": "Source punchline",
            "AssemblyVersion": "1.2.3.0",
            "DalamudApiLevel": 15,
            "IconUrl": "https://example.test/icon.png",
        }
        release_url = "https://example.test/stable.zip"
        repo_url = "https://example.test/dpc"
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            feed = folder / "pluginmaster.json"
            feed.write_text("[]", encoding="utf-8")
            manifest = folder / "manifest.json"
            manifest.write_text(json.dumps(manifest_data), encoding="utf-8")
            subprocess.run(
                [
                    sys.executable, str(UPDATE_FEED), "--feed-repo-dir", temporary_directory,
                    "--mode", "stable", "--dpc-repo-url", repo_url, "--manifest", str(manifest),
                    "--download-url", release_url, "--assembly-version", "1.2.3.0",
                    "--repo-url", "https://example.test/source",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            entry, = json.loads(feed.read_text(encoding="utf-8"))

        self.assertEqual(entry["Name"], "xBMR")
        self.assertEqual(entry["Author"], "DPC")
        self.assertEqual(entry["RepoUrl"], repo_url)
        self.assertIn("BossMod Reborn", entry["Description"])
        self.assertIn("combat assistance", entry["Punchline"])
        self.assertEqual(entry["DownloadLinkInstall"], release_url)
        self.assertEqual(entry["DownloadLinkUpdate"], release_url)
        self.assertEqual(entry["IconUrl"], manifest_data["IconUrl"])

    def test_testing_updates_only_testing_fields(self):
        stable_url = "https://example.test/Plugin-v1.2.3/Plugin.zip"
        testing_url = "https://example.test/Plugin-v1.3.0-testing.2/Plugin.zip"
        stable_entry = {
            "InternalName": "Plugin",
            "Name": "Stable name",
            "Description": "Stable description",
            "AssemblyVersion": "1.2.3.0",
            "DalamudApiLevel": 15,
            "MinimumDalamudVersion": "15.0.0.0",
            "DownloadLinkInstall": stable_url,
            "DownloadLinkUpdate": stable_url,
            "TestingAssemblyVersion": "1.3.0.1",
            "TestingDalamudApiLevel": 15,
            "DownloadLinkTesting": "https://example.test/Plugin-v1.3.0-testing.1/Plugin.zip",
            "RepoUrl": "https://example.test/stable-repo",
            "LastUpdate": 123,
        }
        other_entry = {"InternalName": "OtherPlugin", "AssemblyVersion": "2.0.0.0"}
        testing_manifest = {
            "InternalName": "Plugin",
            "Name": "Testing name",
            "Description": "Testing description",
            "AssemblyVersion": "1.3.0.2",
            "DalamudApiLevel": "16",
            "MinimumDalamudVersion": "16.0.0.0",
            "IconUrl": "https://example.test/testing-icon.png",
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            feed = directory / "pluginmaster.json"
            feed.write_text(json.dumps([other_entry, stable_entry]), encoding="utf-8")
            manifest = directory / "Plugin.json"
            manifest.write_text(json.dumps(testing_manifest), encoding="utf-8")

            subprocess.run(
                [
                    sys.executable, str(UPDATE_FEED),
                    "--feed-repo-dir", str(directory),
                    "--mode", "testing",
                    "--manifest", str(manifest),
                    "--download-url", testing_url,
                    "--assembly-version", "1.3.0.2",
                    "--repo-url", "https://example.test/testing-repo",
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertEqual(
                json.loads(feed.read_text(encoding="utf-8")),
                [
                    other_entry,
                    {
                        **stable_entry,
                        "TestingAssemblyVersion": "1.3.0.2",
                        "TestingDalamudApiLevel": 16,
                        "DownloadLinkTesting": testing_url,
                    },
                ],
            )

    def test_tinkerbox_replaces_xelstweaks_only_when_stable_and_blocks_republication(self):
        legacy = {
            "InternalName": "XelsTweaks",
            "AssemblyVersion": "0.20.3.0",
            "TestingAssemblyVersion": "0.21.0.1",
            "DownloadLinkTesting": "https://example.test/legacy-testing.zip",
        }
        other = {"InternalName": "OtherPlugin", "AssemblyVersion": "2.0.0.0"}
        version = "0.21.0.0"
        download_url = "https://example.test/Tinkerbox.zip"

        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            feed = directory / "pluginmaster.json"
            feed.write_text(json.dumps([legacy, other]), encoding="utf-8")
            manifest = directory / "manifest.json"

            def publish(internal_name, mode):
                manifest.write_text(json.dumps({
                    "InternalName": internal_name,
                    "Name": internal_name,
                    "AssemblyVersion": version,
                    "DalamudApiLevel": 15,
                }), encoding="utf-8")
                return subprocess.run(
                    [sys.executable, str(UPDATE_FEED), "--feed-repo-dir", temporary_directory,
                     "--mode", mode, "--manifest", str(manifest), "--download-url", download_url,
                     "--assembly-version", version, "--repo-url", "https://example.test/dpc"],
                    capture_output=True,
                    text=True,
                )

            testing = publish("Tinkerbox", "testing")
            self.assertEqual(testing.returncode, 0, testing.stderr)
            self.assertEqual(json.loads(feed.read_text(encoding="utf-8")), [legacy, other])

            stable = publish("Tinkerbox", "stable")
            self.assertEqual(stable.returncode, 0, stable.stderr)
            published = feed.read_text(encoding="utf-8")
            kept, tinkerbox = json.loads(published)
            self.assertEqual(kept, other)
            self.assertEqual(tinkerbox["InternalName"], "Tinkerbox")
            self.assertEqual(tinkerbox["Author"], "DPC")
            self.assertEqual(tinkerbox["DownloadLinkInstall"], download_url)
            self.assertEqual(tinkerbox["DownloadLinkTesting"], "")
            self.assertNotIn("TestingAssemblyVersion", tinkerbox)

            for mode in ("stable", "testing"):
                with self.subTest(mode=mode):
                    rejected = publish("XelsTweaks", mode)
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertIn("Tinkerbox has replaced XelsTweaks", rejected.stderr)
                    self.assertEqual(feed.read_text(encoding="utf-8"), published)
