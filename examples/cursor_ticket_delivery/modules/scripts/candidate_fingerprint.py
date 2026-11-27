#!/usr/bin/env python3
"""Fingerprint tracked and nonignored untracked Git working-tree content."""

import hashlib
import os
from pathlib import Path
import stat
import subprocess


def fingerprint(workspace: str) -> str:
    """Return a SHA-256 identity for candidate paths, types, modes and bytes.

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
    digest = hashlib.sha256(b"transist-candidate-v1\0")
    for name in sorted(set(filter(None, listing.split(b"\0")))):
        path = root / os.fsdecode(name)
        digest.update(len(name).to_bytes(8, "big"))
        digest.update(name)
        try:
            metadata = path.lstat()
        except FileNotFoundError:
            digest.update(b"deleted\0")
            continue
        if stat.S_ISLNK(metadata.st_mode):
            value = os.fsencode(os.readlink(path))
        elif stat.S_ISREG(metadata.st_mode):
            digest.update(b"file\0" + (b"x" if metadata.st_mode & 0o111 else b"-"))
            content = hashlib.sha256()
            with path.open("rb") as source:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    content.update(block)
            digest.update(content.digest())
            continue
        else:
            raise ValueError("unsupported candidate file type")
        digest.update(b"link\0" + len(value).to_bytes(8, "big") + value)
    return digest.hexdigest()
