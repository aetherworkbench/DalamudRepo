import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


publisher = load_script("github-publish")
validator = load_script("validate-feed")


def feed(*entries):
    return json.dumps(list(entries)).encode()


class CatalogPullTest(unittest.TestCase):
    def setUp(self):
        self.args = SimpleNamespace(
            tag="Example-v1.2.3",
            internal_name="Example",
            source_sha="a" * 40,
            prerelease=False,
        )
        self.branch = "dpc-release/Example-v1.2.3"
        self.release_url = "https://github.com/aetherworkbench/DalamudRepo/releases/tag/Example-v1.2.3"
        self.pull_url = "https://github.com/aetherworkbench/DalamudRepo/pull/42"
        self.marker = f"<!-- dpc-source-sha:{self.args.source_sha} -->"
        self.before = {"Example": {"InternalName": "Example", "AssemblyVersion": "1.2.2.0"}}
        self.staged = {"Example": {"InternalName": "Example", "AssemblyVersion": "1.2.3.0"}}

    def submit(self):
        return publisher.submit_feed_pull("test-token", self.before, self.staged, self.args, self.release_url, self.marker)

    def test_creates_ready_pull_without_writing_main(self):
        base = "b" * 40
        unrelated = {"InternalName": "Other", "AssemblyVersion": "1.0.0.0"}
        responses = [
            {"object": {"sha": base}},
            [],
            publisher.ApiError("GET", "release ref", 404),
            {"tree": {"sha": "c" * 40}},
            {"sha": "d" * 40},
            {"sha": "e" * 40},
            {},
            {"html_url": self.pull_url},
        ]
        with (
            patch.object(publisher, "api", side_effect=responses) as api,
            patch.object(publisher, "read_feed", return_value=feed(*self.before.values(), unrelated)),
        ):
            self.assertEqual(self.submit(), self.pull_url)

        updates = {(call.args[0], call.args[1]): call.kwargs.get("payload") for call in api.call_args_list}
        tree = updates["POST", f"{publisher.API}/git/trees"]["tree"]
        self.assertEqual(len(tree), 1)
        self.assertEqual(tree[0]["path"], "pluginmaster.json")
        self.assertEqual(json.loads(tree[0]["content"]), [*self.staged.values(), unrelated])
        self.assertEqual(updates["POST", f"{publisher.API}/git/refs"]["ref"], f"refs/heads/{self.branch}")
        pull = updates["POST", f"{publisher.API}/pulls"]
        self.assertEqual(pull["base"], "main")
        self.assertEqual(pull["head"], self.branch)
        self.assertFalse(pull["draft"])
        self.assertFalse(any(method in {"PUT", "PATCH"} for method, _ in updates))

    def test_retry_reuses_existing_ready_pull(self):
        base, head = "b" * 40, "c" * 40
        existing = {"state": "open", "draft": False, "body": self.marker, "html_url": self.pull_url}
        with (
            patch.object(publisher, "branch_head", side_effect=[base, head]),
            patch.object(publisher, "read_feed", return_value=feed(*self.before.values())),
            patch.object(publisher, "find_feed_pull", return_value=existing),
            patch.object(publisher, "verify_feed_branch", return_value=base),
            patch.object(publisher, "write_feed_branch") as write,
            patch.object(publisher, "api") as api,
        ):
            self.assertEqual(self.submit(), self.pull_url)
        write.assert_not_called()
        api.assert_not_called()

    def test_retry_rejects_an_update_to_the_same_plugin(self):
        latest = feed({"InternalName": "Example", "AssemblyVersion": "1.2.4.0"})
        with (
            patch.object(publisher, "branch_head", return_value="b" * 40),
            patch.object(publisher, "read_feed", return_value=latest),
            patch.object(publisher, "api") as api,
        ):
            with self.assertRaisesRegex(ValueError, "changed during publication"):
                self.submit()
        api.assert_not_called()

    def test_already_live_candidate_creates_no_pull(self):
        with (
            patch.object(publisher, "branch_head", return_value="b" * 40),
            patch.object(publisher, "read_feed", return_value=feed(*self.staged.values())),
            patch.object(publisher, "api") as api,
        ):
            self.assertEqual(self.submit(), "")
        api.assert_not_called()

    def test_candidate_live_at_staging_time_can_be_superseded(self):
        self.before = self.staged
        latest = feed({"InternalName": "Example", "AssemblyVersion": "1.2.4.0"})
        with (
            patch.object(publisher, "branch_head", return_value="b" * 40),
            patch.object(publisher, "read_feed", return_value=latest),
            patch.object(publisher, "api") as api,
        ):
            with self.assertRaisesRegex(ValueError, "changed during publication"):
                self.submit()
        api.assert_not_called()

    def test_refresh_updates_branch_without_force(self):
        head, base = "a" * 40, "b" * 40
        responses = [{"tree": {"sha": "c" * 40}}, {"sha": "d" * 40}, {"sha": "e" * 40}, {}]
        with patch.object(publisher, "api", side_effect=responses) as api:
            publisher.write_feed_branch("test-token", self.branch, head, base, b"[]", "chore: update feed")
        self.assertEqual(api.call_args_list[2].kwargs["payload"]["parents"], [head, base])
        self.assertEqual(api.call_args.args[:2], ("PATCH", f"{publisher.API}/git/refs/heads/{self.branch}"))
        self.assertEqual(api.call_args.kwargs["payload"], {"sha": "e" * 40, "force": False})


class ChangedPackagesTest(unittest.TestCase):
    def test_only_checks_changed_package_and_verifies_its_version(self):
        prefix = "https://github.com/aetherworkbench/DalamudRepo/releases/download"
        stable_url = f"{prefix}/Example-v1.2.2/Example.zip"
        new_url = f"{prefix}/Example-v1.2.3/Example.zip"
        old = {
            "InternalName": "Example",
            "AssemblyVersion": "1.2.2.0",
            "DalamudApiLevel": 15,
            "DownloadLinkInstall": stable_url,
            "DownloadLinkUpdate": stable_url,
        }
        new = dict(old, AssemblyVersion="1.2.3.0", DownloadLinkInstall=new_url, DownloadLinkUpdate=new_url)
        unrelated = dict(old, InternalName="Other", DownloadLinkInstall=f"{prefix}/Other-v1.2.2/Other.zip")

        with tempfile.TemporaryDirectory() as work:
            baseline_path = Path(work) / "before.json"
            baseline_path.write_bytes(feed(old, unrelated))
            feed_path = Path(work) / "after.json"
            feed_path.write_bytes(feed(new, unrelated))
            argv = ["validate-feed", "--feed", str(feed_path), "--changed-from", str(baseline_path)]
            for version in ("1.2.3.0", "1.2.2.0"):
                payload = io.BytesIO()
                with ZipFile(payload, "w") as archive:
                    archive.writestr(
                        "Example.json",
                        json.dumps(
                            {"InternalName": "Example", "AssemblyVersion": version, "DalamudApiLevel": 15}
                        ),
                    )
                with (
                    patch.object(sys, "argv", argv),
                    patch.object(validator, "fetch", return_value=payload.getvalue()) as fetch,
                ):
                    if version == new["AssemblyVersion"]:
                        self.assertEqual(validator.main(), 0)
                    else:
                        with self.assertRaisesRegex(SystemExit, "package differs from the proposed feed"):
                            validator.main()
                fetch.assert_called_once_with(new_url)
