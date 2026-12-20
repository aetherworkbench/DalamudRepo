#!/usr/bin/env python3
"""Retire the standalone feed entry only alongside the packaged replacement."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import zipfile


POLICY = {
    "schemaVersion": 1,
    "retiredPlugin": "XelsCombatAI",
    "replacementPlugin": "BossModReborn",
    "mandatoryRemoval": True,
    "preserveConfiguration": True,
}


def retire(feed_path: Path, package_path: Path, expected_version: str, expected_url: str, repo_url: str) -> None:
    # Read the actual release package, not an independently supplied manifest.
    with zipfile.ZipFile(package_path) as package:
        if package.namelist().count("XCAI-retirement.json") != 1:
            raise ValueError("Replacement package does not contain the XCAI retirement policy")
        if json.loads(package.read("XCAI-retirement.json")) != POLICY:
            raise ValueError("Replacement retirement policy does not match the approved migration")
        manifest = json.loads(package.read("BossModReborn.json"))
        if manifest.get("InternalName") != "BossModReborn" or manifest.get("AssemblyVersion") != expected_version:
            raise ValueError("Replacement package version or identity does not match the stable feed update")
        if "BossModReborn.dll" not in package.namelist():
            raise ValueError("Replacement package is missing the plugin")
    entries = json.loads(feed_path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("Feed must be an array")
    replacements = [item for item in entries if item.get("InternalName") == "BossModReborn"]
    if len(replacements) != 1:
        raise ValueError("Feed must contain exactly one replacement")
    replacement = replacements[0]
    if (replacement.get("AssemblyVersion") != expected_version
            or replacement.get("DownloadLinkInstall") != expected_url
            or replacement.get("DownloadLinkUpdate") != expected_url
            or replacement.get("RepoUrl", "").rstrip("/") != repo_url.rstrip("/")
            or replacement.get("IsHide", False)):
        raise ValueError("Merged xBMR must be the visible stable replacement before retiring XCAI")
    remaining = [item for item in entries if item.get("InternalName") != "XelsCombatAI"]
    feed_path.write_text(json.dumps(remaining, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", required=True, type=Path)
    parser.add_argument("--replacement-package", required=True, type=Path)
    parser.add_argument("--assembly-version", required=True)
    parser.add_argument("--download-url", required=True)
    parser.add_argument("--repo-url", required=True)
    args = parser.parse_args()
    retire(args.feed, args.replacement_package, args.assembly_version, args.download_url, args.repo_url)


if __name__ == "__main__":
    main()
