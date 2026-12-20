#!/usr/bin/env python3
"""Verify that a stable release was triggered by a merge to this repository's main."""

import argparse
import json
import os
import re
from pathlib import Path


def verify_event(event, *, repository, source_sha, automatic_stable):
    pull_request = event.get("pull_request") or {}
    base = pull_request.get("base") or {}
    if (
        automatic_stable != "true"
        or not re.fullmatch(r"[a-f0-9]{40}", source_sha)
        or event.get("action") != "closed"
        or pull_request.get("merged") is not True
        or pull_request.get("merge_commit_sha") != source_sha
        or base.get("ref") != "main"
        or (base.get("repo") or {}).get("full_name") != repository
    ):
        raise ValueError("Automatic stable publication requires the exact commit merged to main.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_sha")
    args = parser.parse_args()
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        parser.error("Expected a GitHub pull_request event.")
    if os.environ.get("GITHUB_REF") != "refs/heads/main":
        parser.error("Expected the merged event on main.")
    if os.environ.get("GITHUB_SHA") != args.source_sha:
        parser.error("The run SHA differs from the release SHA.")
    try:
        verify_event(
            json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text()),
            repository=os.environ["GITHUB_REPOSITORY"],
            source_sha=args.source_sha,
            automatic_stable=os.environ.get("DPC_AUTOMATIC_STABLE"),
        )
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
