#!/usr/bin/env python3
"""Publish verified Dalamud release assets and transactionally merge the public feed."""

import argparse
import base64
import hashlib
import io
import json
import mimetypes
import os
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

CATALOG = "aetherworkbench/DalamudRepo"
API = f"https://api.github.com/repos/{CATALOG}"
FEED_PATH = "pluginmaster.json"
RAW_FEED = f"https://raw.githubusercontent.com/{CATALOG}/main/{FEED_PATH}"
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class ApiError(RuntimeError):
    def __init__(self, method, url, status):
        super().__init__(f"GitHub API {method} {url} returned HTTP {status}")
        self.status = status


def api(method, url, token, *, payload=None, binary=None, content_type=None):
    if payload is not None:
        binary = json.dumps(payload).encode()
        content_type = "application/json"

    request = urllib.request.Request(url, data=binary, method=method)
    request.add_header("Authorization", f"Bearer {token}")
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("X-GitHub-Api-Version", "2026-03-10")
    if content_type:
        request.add_header("Content-Type", content_type)
    try:
        # Never forward an installation token to an API redirect target.
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=180) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise ApiError(method, url, error.code) from None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def anonymous(url):
    request = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "Dalamud Repository"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return response.read()


def find_release(token, tag):
    try:
        return api("GET", f"{API}/releases/tags/{tag}", token)
    except ApiError as error:
        if error.status != 404:
            raise

    # The tag endpoint returns published releases. Authenticated listing also sees drafts.
    page = 1
    while True:
        releases = api("GET", f"{API}/releases?per_page=100&page={page}", token)
        for release in releases:
            if release["tag_name"] == tag:
                return release
        if len(releases) < 100:
            return None
        page += 1


def zip_members(payload):
    with ZipFile(io.BytesIO(payload)) as archive:
        members = archive.namelist()
        if len(members) != len(set(members)):
            raise ValueError("ZIP contains duplicate members")
        for member in members:
            path = PurePosixPath(member)
            if path.is_absolute() or ".." in path.parts or "\\" in member:
                raise ValueError("ZIP contains an unsafe member path")
        return {member: hashlib.sha256(archive.read(member)).digest() for member in members}


def verify_package(payload, expected):
    zip_members(payload)
    with ZipFile(io.BytesIO(payload)) as archive:
        name = f"{expected['InternalName']}.json"
        candidates = [member for member in archive.namelist() if PurePosixPath(member).name == name]
        if len(candidates) != 1:
            raise ValueError("Plugin package must contain exactly one plugin manifest")
        packaged = json.loads(archive.read(candidates[0]))
    verify_manifest(packaged, expected)


def verify_manifest(manifest, expected):
    if any(str(manifest.get(field)) != str(value) for field, value in expected.items()):
        raise ValueError("Plugin manifest does not match the approved identity, API, and version")


def feed_entries(contents):
    entries = json.loads(contents)
    if not isinstance(entries, list):
        raise ValueError("Feed must be a JSON array")
    result = {}
    for entry in entries:
        name = entry.get("InternalName") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not name or name in result:
            raise ValueError("Missing or duplicate feed InternalName")
        result[name] = entry
    return result


def release_fields(args, download):
    if args.prerelease:
        return {
            "TestingAssemblyVersion": args.assembly_version,
            "TestingDalamudApiLevel": args.api_level,
            "DownloadLinkTesting": download,
        }
    return {
        "AssemblyVersion": args.assembly_version,
        "DalamudApiLevel": args.api_level,
        "DownloadLinkInstall": download,
        "DownloadLinkUpdate": download,
    }


def merge_feed(before, staged, current):
    latest = feed_entries(current)
    merged = latest.copy()
    for name in before.keys() | staged.keys():
        original, desired = before.get(name), staged.get(name)
        if original == desired or latest.get(name) == desired:
            continue
        if latest.get(name) != original:
            raise ValueError(f"{name} changed during publication. Restage it against the current feed.")
        if desired is None:
            del merged[name]
        else:
            merged[name] = desired
    if merged == latest:
        return current
    return (json.dumps([merged[name] for name in sorted(merged)], indent=2) + "\n").encode()


def current_feed(token):
    file = api("GET", f"{API}/contents/{FEED_PATH}?ref=main", token)
    return file["sha"], base64.b64decode(file["content"])


def update_feed(token, before, staged, name, prerelease):
    # The installation token is scoped to the public catalog only.
    feed_url = f"{API}/contents/{FEED_PATH}"
    for attempt in range(3):
        sha, current = current_feed(token)
        desired = merge_feed(before, staged, current)
        if desired == current:
            return
        channel = "testing" if prerelease else "stable"
        try:
            api("PUT", feed_url, token, payload={
                "message": f"chore: update {name} {channel} feed",
                "branch": "main",
                "sha": sha,
                "content": base64.b64encode(desired).decode(),
            })
        except ApiError as error:
            if error.status not in {409, 422} or attempt == 2:
                raise
        else:
            return


def asset_digest(payload):
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def attach_assets(token, release, assets):
    existing = {asset["name"]: asset for asset in release["assets"]}
    for name, payload in assets.items():
        current = existing.get(name)
        if current:
            if current.get("digest") != asset_digest(payload):
                raise ValueError(f"Existing release asset {name} differs from the prepared asset")
            continue
        if not release["draft"]:
            raise ValueError(f"Published release is missing {name}. Publish a new version instead.")
        endpoint = f"https://uploads.github.com/repos/{CATALOG}/releases/{int(release['id'])}/assets"
        mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
        uploaded = api("POST", f"{endpoint}?name={urllib.parse.quote(name, safe='')}", token,
                       binary=payload, content_type=mime)
        if uploaded.get("digest") != asset_digest(payload):
            raise ValueError(f"GitHub reported a different digest for {name}")


def verify_public_assets(download_base, assets):
    for name, expected in assets.items():
        for attempt in range(4):
            try:
                payload = anonymous(f"{download_base}/{name}")
                break
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        if payload != expected:
            raise ValueError(f"Unauthenticated download differs for {name}")


def version_key(value):
    parts = str(value).split(".")
    if not 3 <= len(parts) <= 4 or any(not part.isdigit() for part in parts):
        raise ValueError(f"Invalid feed version: {value}")
    return tuple((list(map(int, parts)) + [0])[:4])


def verify_stage(before, staged, args, expected):
    entry = staged.get(args.internal_name, {})
    if any(str(entry.get(field)) != str(value) for field, value in expected.items()):
        raise ValueError("The staged feed does not match the prepared plugin and downloads")
    existing = before.get(args.internal_name)
    if args.prerelease and (
        existing is None
        or {field: value for field, value in entry.items() if field not in expected}
        != {field: value for field, value in existing.items() if field not in expected}
    ):
        raise ValueError("A testing release may only change testing fields on an existing stable entry")
    if existing is not None:
        field = "TestingAssemblyVersion" if args.prerelease else "AssemblyVersion"
        if existing.get(field):
            previous = version_key(existing[field])
            proposed = version_key(args.assembly_version)
            same_asset = all(str(existing.get(field)) == str(value) for field, value in expected.items())
            if proposed < previous or (proposed == previous and not same_asset):
                raise ValueError("The candidate regresses or changes an existing immutable version")

    allowed = {args.internal_name}
    if not args.prerelease:
        replacement = {"Tinkerbox": "XelsTweaks", "BossModReborn": "XelsCombatAI"}.get(args.internal_name)
        if replacement and replacement not in staged:
            allowed.add(replacement)
        if args.internal_name == "Tinkerbox" and replacement in staged:
            raise ValueError("A stable Tinkerbox release must retire the old feed entry")
    if args.internal_name == "XelsTweaks" and "Tinkerbox" in before:
        raise ValueError("Tinkerbox has replaced the old feed entry")
    if any(before.get(name) != staged.get(name) for name in (before.keys() | staged.keys()) - allowed):
        raise ValueError("The staged feed changes unrelated entries")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, choices=[CATALOG])
    parser.add_argument("--tag", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--notes", required=True, type=Path)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--feed-dir", required=True, type=Path)
    parser.add_argument("--internal-name", required=True)
    parser.add_argument("--assembly-version", required=True)
    parser.add_argument("--api-level", required=True, type=int)
    parser.add_argument("--prerelease", action="store_true")
    parser.add_argument("--asset", required=True, action="append", type=Path)
    parser.add_argument("--check-only", action="store_true", help="Verify staged files without contacting GitHub")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}", args.source_sha):
        parser.error("A full approved source SHA is required")
    if not SAFE_NAME.fullmatch(args.internal_name) or not SAFE_NAME.fullmatch(args.tag):
        parser.error("Invalid plugin or release identifier")
    if not args.tag.startswith(f"{args.internal_name}-v") or args.internal_name == "XelsCombatAI":
        parser.error("Invalid or retired plugin release")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", args.assembly_version) or args.api_level <= 0:
        parser.error("Invalid assembly version or Dalamud API level")
    assets = {}
    for asset in args.asset:
        if not SAFE_NAME.fullmatch(asset.name) or asset.name in assets:
            parser.error("Invalid or duplicate release asset filename")
        assets[asset.name] = asset.read_bytes()
    plugin_zip = f"{args.internal_name}.zip"
    plugin_manifest = f"{args.internal_name}.json"
    expected_manifest = {
        "InternalName": args.internal_name,
        "AssemblyVersion": args.assembly_version,
        "DalamudApiLevel": args.api_level,
        "Author": "DPC",
        "RepoUrl": f"https://github.com/{CATALOG}",
    }
    verify_manifest(json.loads(assets[plugin_manifest]), expected_manifest)
    verify_package(assets[plugin_zip], expected_manifest)

    download_base = f"https://github.com/{CATALOG}/releases/download/{args.tag}"
    expected_feed = release_fields(args, f"{download_base}/{plugin_zip}")
    before = feed_entries(subprocess.check_output(["git", "-C", str(args.feed_dir), "show", f"HEAD:{FEED_PATH}"]))
    staged = feed_entries((args.feed_dir / FEED_PATH).read_bytes())
    verify_stage(before, staged, args, expected_feed)
    notes = args.notes.read_text().rstrip()
    if args.check_only:
        print(f"Verified staged {args.tag} ({args.assembly_version}) and its feed update")
        return

    token = os.environ.get("DPC_PUBLISH_TOKEN")
    if not token:
        parser.error("DPC_PUBLISH_TOKEN must contain the restricted catalog installation token")
    _, latest = current_feed(token)
    merge_feed(before, staged, latest)

    marker = f"<!-- dpc-source-sha:{args.source_sha} -->"
    release = find_release(token, args.tag)
    if release is None:
        release = api("POST", f"{API}/releases", token, payload={
            "tag_name": args.tag, "target_commitish": "main", "name": args.title,
            "body": notes + "\n\n" + marker + "\n",
            "draft": True, "prerelease": args.prerelease, "make_latest": "false",
        })
    if marker not in (release.get("body") or "") or release["prerelease"] != args.prerelease:
        raise ValueError("Existing release does not match the approved source and release channel")

    attach_assets(token, release, assets)
    if release["draft"]:
        api("PATCH", f"{API}/releases/{int(release['id'])}", token, payload={
            "draft": False, "make_latest": "false" if args.prerelease else "true",
        })

    verify_public_assets(download_base, assets)
    update_feed(token, before, staged, args.internal_name, args.prerelease)
    for attempt in range(4):
        live = feed_entries(anonymous(RAW_FEED)).get(args.internal_name, {})
        if all(str(live.get(field)) == str(value) for field, value in expected_feed.items()):
            print(f"https://github.com/{CATALOG}/releases/tag/{args.tag}")
            return
        if attempt < 3:
            time.sleep(2 ** attempt)
    raise ValueError("The public feed does not show the approved release")


if __name__ == "__main__":
    main()
