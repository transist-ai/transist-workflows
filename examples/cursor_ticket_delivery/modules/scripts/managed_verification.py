#!/usr/bin/env python3
"""Check opt-in Docker prerequisites without exposing subprocess output."""

import argparse
import re
import subprocess
import sys


IMAGE = re.compile(
    r"[a-z0-9]+(?:[._-][a-z0-9]+)*(?::[0-9]+)?(?:/[a-z0-9]+(?:[._-][a-z0-9]+)*)*(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127})?(?:@sha256:[a-f0-9]{64})?"
)
MESSAGES = {
    "missing_tool": "Install Docker and docker-compose in the managed process PATH.",
    "daemon_unreachable": "Make the authorized Docker daemon and context reachable.",
    "registry_denied": "Authorize the managed process to access the image registry.",
    "manifest_unavailable": "Check that the configured image manifest exists and is accessible.",
    "probe_failure": "Inspect the managed process environment and Docker access, then retry.",
    "invalid_profile": "Set verification_profile to off or docker_make.",
    "invalid_image": "Set verification_base_image to a valid image reference without credentials.",
}


def fail(reason: str) -> None:
    """Exit with a stable, sanitized reason and operator action."""
    print(f"{reason}: {MESSAGES[reason]}", file=sys.stderr)
    raise SystemExit(1)


def probe(profile: str, image: str, workspace: str) -> None:
    """Validate configuration and probe prerequisites in the target workspace."""
    if profile not in {"off", "docker_make"}:
        fail("invalid_profile")
    if profile == "off":
        return
    if not image or len(image) > 255 or not IMAGE.fullmatch(image):
        fail("invalid_image")
    for command, stage in (
        (["docker", "info"], "daemon"),
        (["docker-compose", "version"], "compose"),
        (["docker", "manifest", "inspect", image], "manifest"),
    ):
        try:
            result = subprocess.run(
                command,
                cwd=workspace,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=30,
                check=False,
            )
        except FileNotFoundError:
            fail("missing_tool")
        except (OSError, subprocess.SubprocessError):
            fail("probe_failure")
        if result.returncode:
            error = result.stderr.lower()
            if stage == "daemon" and any(
                token in error
                for token in (
                    b"cannot connect",
                    b"connection refused",
                    b"daemon is not running",
                    b"error during connect",
                    b"no such host",
                )
            ):
                fail("daemon_unreachable")
            if stage == "manifest" and any(
                token in error
                for token in (b"403", b"401", b"unauthorized", b"denied", b"forbidden")
            ):
                fail("registry_denied")
            if stage == "manifest" and any(
                token in error
                for token in (
                    b"manifest unknown",
                    b"manifest not found",
                    b"no such manifest",
                    b"not found",
                )
            ):
                fail("manifest_unavailable")
            fail("probe_failure")


def main() -> None:
    """Read workflow bindings and perform the readiness check."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    probe(args.profile, args.image, args.workspace)


if __name__ == "__main__":
    main()
