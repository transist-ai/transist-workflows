#!/usr/bin/env python3
"""Project a staged attachment tree to bounded lossless file-only model context."""

import base64
import json
from pathlib import Path
import sys

MAX_CONTEXT_BYTES = 262144


def parse_limit(value: str) -> int:
    """Validate the run input before any Jira calls or document writes."""
    if (
        not value.isascii()
        or not value.isdecimal()
        or not 1 <= int(value) <= MAX_CONTEXT_BYTES
    ):
        raise ValueError(
            "jira_attachment_context_max_bytes must be an integer "
            f"from 1 to {MAX_CONTEXT_BYTES}"
        )
    return int(value)


def project(tree: Path, output: Path, limit: int) -> None:
    """Preserve exact member bytes as base64; fail before provider on overflow."""
    if not tree.is_absolute() or not output.is_absolute() or not tree.is_dir():
        raise ValueError("absolute staged tree and output required")
    members = {}
    for member in sorted(tree.rglob("*")):
        if member.is_symlink() or not (member.is_file() or member.is_dir()):
            raise ValueError("nonregular attachment member")
        if member.is_file():
            size = member.stat().st_size
            if size > limit:
                raise ValueError(
                    f"attachment file has {size} raw bytes; "
                    f"jira_attachment_context_max_bytes is {limit}"
                )
            members[member.relative_to(tree).as_posix()] = base64.b64encode(
                member.read_bytes()
            ).decode("ascii")
    raw = json.dumps(
        {"encoding": "base64", "members": members}, sort_keys=True
    ).encode()
    if len(raw) > limit:
        raise ValueError(
            f"attachment context has {len(raw)} encoded bytes; "
            f"jira_attachment_context_max_bytes is {limit}"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(raw)


if __name__ == "__main__":
    if sys.argv[1] == "--validate-limit":
        parse_limit(sys.argv[2])
    else:
        project(Path(sys.argv[1]), Path(sys.argv[2]), parse_limit(sys.argv[3]))
