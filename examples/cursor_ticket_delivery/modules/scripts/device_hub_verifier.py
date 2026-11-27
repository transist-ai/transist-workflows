#!/usr/bin/env python3
"""Reference verifier for a deployment using Docker and Device Hub's Makefile."""

import json
import os
import re
import subprocess
import sys


# Set in the deployment package before signing; never bind it from run inputs.
BASE_IMAGE = ""
TARGETS = ("format", "lint", "test", "dialyzer")
IMAGE = re.compile(r"[a-z0-9][a-zA-Z0-9._:/@-]{0,254}")


def result(status: str, diagnostic: str = "") -> dict[str, str]:
    """Build a verdict using only fixed operator messages and target names."""
    return {"status": status, **({"diagnostic": diagnostic} if diagnostic else {})}


def command(argv: list[str], timeout: int) -> tuple[int, bytes]:
    """Run one fixed command and retain a bounded diagnostic tail."""
    # The shared runner owns the process-group deadline for this adapter and its
    # descendants. A local timeout lets it report a more specific blocker.
    with subprocess.Popen(
        argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    ) as child:
        assert child.stdout is not None
        # Redirect verbose Make output at the command boundary; the probe can
        # distinguish access errors without forwarding raw output to Transist.
        import selectors
        import time

        deadline = time.monotonic() + timeout
        tail = b""
        try:
            with selectors.DefaultSelector() as poll:
                poll.register(child.stdout, selectors.EVENT_READ)
                while True:
                    if not poll.select(max(0, deadline - time.monotonic())):
                        raise subprocess.TimeoutExpired(argv, timeout)
                    block = os.read(child.stdout.fileno(), 8192)
                    if not block:
                        break
                    tail = (tail + block.lower())[-8192:]
            return child.wait(timeout=max(0, deadline - time.monotonic())), tail
        except subprocess.TimeoutExpired:
            child.kill()
            raise


def probe(image: str) -> dict[str, str]:
    """Check the authorized daemon, Compose, and manifest without mutation."""
    if not IMAGE.fullmatch(image) or "//" in image:
        return result("failed", "Configure a valid base image in the verifier package.")
    for argv, reason in (
        (
            ["docker", "info"],
            "daemon_unreachable: Make the authorized daemon reachable.",
        ),
        (["docker-compose", "version"], "Make the installed Docker Compose available."),
        (
            ["docker", "manifest", "inspect", image],
            "Check the configured image manifest and registry access.",
        ),
    ):
        code, output = command(argv, 30)
        if code:
            if argv[1] == "manifest" and any(
                token in output
                for token in (b"403", b"401", b"denied", b"unauthorized", b"forbidden")
            ):
                reason = "registry_denied: Authorize access to the configured registry."
            return result("failed", reason)
    return result("passed")


def verify(phase: str, image: str) -> dict[str, str]:
    """Run ordered project checks or report that verification could not run."""
    try:
        ready = probe(image)
        if ready["status"] != "passed" or phase == "readiness":
            return ready
        for target in TARGETS:
            code, output = command(["make", target], 900)
            if code:
                if any(
                    token in output
                    for token in (
                        b"cannot connect to the docker daemon",
                        b"daemon is not running",
                    )
                ):
                    return result(
                        "failed",
                        "daemon_unreachable: Restore authorized Docker access.",
                    )
                if any(
                    token in output
                    for token in (
                        b"unauthorized: authentication required",
                        b"denied: requested access",
                        b"registry returned 403",
                    )
                ):
                    return result(
                        "failed", "registry_denied: Restore authorized registry access."
                    )
                ready = probe(image)
                if ready["status"] != "passed":
                    return ready
                return result("not_passed", f"make {target} did not pass.")
        return result("passed")
    except FileNotFoundError:
        return result(
            "failed",
            "Install Docker, Docker Compose, and Make in the managed environment.",
        )
    except subprocess.TimeoutExpired:
        return result(
            "failed", "A project check timed out; address the cause and retry."
        )
    except OSError:
        return result("failed", "Inspect the project verifier environment and retry.")


if __name__ == "__main__":
    print(json.dumps(verify(sys.argv[1], BASE_IMAGE)))
