#!/usr/bin/env python3
"""Normalize the public manifest and ZIP timestamps for GitHub release assets."""

import argparse
import json
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--repo-url", required=True)
    parser.add_argument("--icon-url", default="")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_bytes())
    manifest.update(Author="DPC", RepoUrl=args.repo_url)
    if args.icon_url:
        manifest["IconUrl"] = args.icon_url
    contents = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    name = f"{manifest['InternalName']}.json"
    temporary = args.archive.with_suffix(".tmp")

    with ZipFile(args.archive) as source, ZipFile(temporary, "w") as target:
        entries = sorted(source.infolist(), key=lambda entry: entry.filename)
        names = [entry.filename for entry in entries]
        if len(set(names)) != len(names):
            raise ValueError("Plugin package contains duplicate ZIP members")
        manifests = [entry for entry in entries if PurePosixPath(entry.filename).name == name]
        if len(manifests) != 1:
            raise ValueError("Plugin package must contain exactly one plugin manifest")
        for entry in entries:
            path = PurePosixPath(entry.filename)
            if path.is_absolute() or ".." in path.parts or "\\" in entry.filename:
                raise ValueError("Plugin package contains an unsafe ZIP member path")
            normalized = ZipInfo(entry.filename)
            normalized.external_attr = entry.external_attr
            normalized.create_system = entry.create_system
            payload = contents if entry is manifests[0] else source.read(entry)
            target.writestr(normalized, payload, compress_type=ZIP_DEFLATED)

    temporary.replace(args.archive)
    args.manifest.write_bytes(contents)


if __name__ == "__main__":
    main()
