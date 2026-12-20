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
from pathlib import Path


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
    parser.add_argument("--allowed-host", action="append")
    args = parser.parse_args()

    allowed_hosts = set(args.allowed_host or ["forge.xel-serv.com", "github.com"])
    data = json.loads(Path(args.feed).read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise SystemExit("Feed must be a non-empty JSON array")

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
            if not args.check_urls:
                continue
            payload = fetch(url)
            try:
                with zipfile.ZipFile(BytesIO(payload)) as archive:
                    if not any(name.endswith(f"{internal_name}.json") for name in archive.namelist()):
                        raise SystemExit(f"{internal_name}: {field} ZIP lacks its manifest")
            except zipfile.BadZipFile as exc:
                raise SystemExit(f"{internal_name}: {field} is not a ZIP") from exc

    print(f"Validated {len(data)} feed entries: {', '.join(sorted(names))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
