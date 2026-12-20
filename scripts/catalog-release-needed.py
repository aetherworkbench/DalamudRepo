#!/usr/bin/env python3
"""Compare a version owned by a source repository with the live stable version."""

import argparse
import json
from pathlib import Path


def version(value):
    parts = value.split(".")
    if len(parts) not in (3, 4) or any(not part.isascii() or not part.isdigit() for part in parts):
        raise ValueError(f"Invalid stable version: {value}")
    return tuple(map(int, parts)) + (0,) * (4 - len(parts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed", type=Path)
    parser.add_argument("internal_name")
    parser.add_argument("candidate")
    parser.add_argument("--previous", help="Version in the first parent of the merge")
    args = parser.parse_args()
    proposed = version(args.candidate)
    if args.previous is not None and version(args.previous) == proposed:
        print("false")
        return
    matches = [
        item["AssemblyVersion"]
        for item in json.loads(args.feed.read_text())
        if item["InternalName"] == args.internal_name
    ]
    if len(matches) != 1:
        parser.error("Automatic stable publication requires one existing stable feed entry.")
    current = version(matches[0])
    if proposed < current:
        parser.error("The proposed stable version is older than the live feed version.")
    print("true" if proposed > current else "false")


if __name__ == "__main__":
    main()
