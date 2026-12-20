#!/usr/bin/env python3
"""Validate the public Dalamud feed and optionally probe public packages."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from io import BytesIO
from pathlib import Path, PurePosixPath


GITHUB_ASSET_PREFIX = "/aetherworkbench/DalamudRepo/releases/download/"


def version_key(value: object) -> tuple[int, int, int, int]:
    parts = str(value or "0.0.0.0").split(".")
    if not 3 <= len(parts) <= 4 or any(not part.isdigit() for part in parts):
        raise ValueError(f"invalid version: {value}")
    numbers = [int(part) for part in parts]
    return tuple((numbers + [0] * 4)[:4])


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Dalamud feed validator"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{url} returned HTTP {exc.code}") from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", default="pluginmaster.json")
    parser.add_argument("--check-urls", action="store_true")
    parser.add_argument("--changed-from", type=Path, help="Verify public packages for releases changed from this feed")
    parser.add_argument("--allowed-host", action="append")
    args = parser.parse_args()

    allowed_hosts = set(args.allowed_host or ["forge.xel-serv.com", "github.com"])
    data = json.loads(Path(args.feed).read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise SystemExit("Feed must be a non-empty JSON array")

    baseline = {}
    if args.changed_from:
        baseline = {entry["InternalName"]: entry for entry in json.loads(args.changed_from.read_text(encoding="utf-8"))}
    checked_packages = set()
    names: set[str] = set()
    for entry in data:
        if not isinstance(entry, dict):
            raise SystemExit("Every feed entry must be an object")
        internal_name = str(entry.get("InternalName") or "")
        if not internal_name or internal_name in names:
            raise SystemExit(f"Missing or duplicate InternalName: {internal_name!r}")
        names.add(internal_name)

        stable = version_key(entry.get("AssemblyVersion"))
        if entry.get("TestingAssemblyVersion") and version_key(entry["TestingAssemblyVersion"]) <= stable:
            raise SystemExit(f"{internal_name}: testing version must be newer than stable")

        for field in ("DownloadLinkInstall", "DownloadLinkUpdate", "DownloadLinkTesting"):
            url = str(entry.get(field) or "")
            if not url:
                continue
            address = urllib.parse.urlsplit(url)
            if address.scheme != "https" or address.netloc not in allowed_hosts:
                raise SystemExit(f"{internal_name}: {field} uses an unapproved host: {url}")
            if address.netloc == "github.com" and not address.path.startswith(GITHUB_ASSET_PREFIX):
                raise SystemExit(f"{internal_name}: {field} is outside the public catalog releases: {url}")
            if not args.check_urls and not args.changed_from:
                continue
            testing = field == "DownloadLinkTesting"
            version_field = "TestingAssemblyVersion" if testing else "AssemblyVersion"
            api_field = "TestingDalamudApiLevel" if testing else "DalamudApiLevel"
            previous = baseline.get(internal_name, {})
            if args.changed_from and all(entry.get(key) == previous.get(key) for key in (field, version_field, api_field)):
                continue
            key = (internal_name, url, str(entry.get(version_field)), str(entry.get(api_field)))
            if key in checked_packages:
                continue
            payload = fetch(url)
            try:
                with zipfile.ZipFile(BytesIO(payload)) as archive:
                    manifests = [
                        name for name in archive.namelist() if PurePosixPath(name).name == f"{internal_name}.json"
                    ]
                    if not manifests:
                        raise SystemExit(f"{internal_name}: {field} ZIP lacks its manifest")
                    if args.changed_from:
                        if len(manifests) != 1:
                            raise SystemExit(f"{internal_name}: {field} ZIP has multiple manifests")
                        manifest = json.loads(archive.read(manifests[0]))
                        if (
                            not isinstance(manifest, dict)
                            or manifest.get("InternalName") != internal_name
                            or not manifest.get("AssemblyVersion")
                            or not entry.get(version_field)
                            or not entry.get(api_field)
                            or version_key(manifest.get("AssemblyVersion")) != version_key(entry.get(version_field))
                            or str(manifest.get("DalamudApiLevel")) != str(entry.get(api_field))
                        ):
                            raise SystemExit(f"{internal_name}: {field} package differs from the proposed feed")
            except zipfile.BadZipFile as exc:
                raise SystemExit(f"{internal_name}: {field} is not a ZIP") from exc
            checked_packages.add(key)

    print(f"Validated {len(data)} feed entries: {', '.join(sorted(names))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
