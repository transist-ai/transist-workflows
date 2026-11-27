#!/usr/bin/env python3
"""Fingerprint tracked and nonignored untracked Git working-tree content."""

import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess


def inventory(workspace: str) -> dict[str, str]:
    """Return per-path SHA-256 identities for candidate types, modes and bytes.

    Deleted tracked files are represented explicitly. Unsupported special files
    and nested repositories fail closed rather than silently disappearing.
    """
    root = Path(workspace)
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        timeout=30,
    ).stdout
    entries = {}
    for name in sorted(set(filter(None, listing.split(b"\0")))):
        key = os.fsdecode(name)
        path = root / key
        digest = hashlib.sha256()
        try:
            metadata = path.lstat()
        except FileNotFoundError:
            entries[key] = digest.hexdigest()
            continue
        if stat.S_ISLNK(metadata.st_mode):
            value = os.fsencode(os.readlink(path))
            digest.update(b"link\0" + value)
        elif stat.S_ISREG(metadata.st_mode):
            digest.update(b"file\0" + (b"x" if metadata.st_mode & 0o111 else b"-"))
            content = hashlib.sha256()
            with path.open("rb") as source:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    content.update(block)
            digest.update(content.digest())
        else:
            raise ValueError("unsupported candidate file type")
        entries[key] = digest.hexdigest()
    return entries


def identity(entries: dict[str, str]) -> str:
    """Hash a path inventory using canonical ASCII JSON."""
    digest = hashlib.sha256(b"transist-candidate-v2\0")
    digest.update(json.dumps(entries, sort_keys=True).encode("ascii"))
    return digest.hexdigest()


def fingerprint(workspace: str) -> str:
    """Return a SHA-256 identity for the current candidate."""
    return identity(inventory(workspace))
