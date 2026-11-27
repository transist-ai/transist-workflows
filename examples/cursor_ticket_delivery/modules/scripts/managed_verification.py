#!/usr/bin/env python3
"""Run the package-bound verifier and bind its verdict to the candidate."""

import argparse
from collections.abc import Callable
import json
import os
from pathlib import Path
import re
import runpy
import selectors
import signal
import subprocess
import sys
import time


Fingerprint = Callable[[str], str]
SCHEMA = "transist.verification.v1"
MAX_RESULT = 4096


def fingerprint_function(script: str) -> Fingerprint:
    """Load the captured candidate fingerprint implementation."""
    return runpy.run_path(script)["fingerprint"]


def run_verifier(command: list[str], workspace: str, timeout: float) -> bytes:
    """Read bounded stdout; terminate the verifier process group on failure."""
    deadline = time.monotonic() + timeout
    with subprocess.Popen(
        command,
        cwd=workspace,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    ) as process:
        try:
            assert process.stdout is not None
            result = bytearray()
            with selectors.DefaultSelector() as poll:
                poll.register(process.stdout, selectors.EVENT_READ)
                while True:
                    if not poll.select(max(0, deadline - time.monotonic())):
                        raise ValueError(
                            "verifier_timeout: Resolve the timeout and retry."
                        )
                    chunk = os.read(
                        process.stdout.fileno(), MAX_RESULT + 1 - len(result)
                    )
                    if not chunk:
                        break
                    result.extend(chunk)
                    if len(result) > MAX_RESULT:
                        raise ValueError("verifier result exceeds its output limit")
            if process.wait(timeout=max(0, deadline - time.monotonic())):
                raise ValueError(
                    "verifier process failed; inspect its deployment and retry"
                )
            return bytes(result)
        except (ValueError, OSError, subprocess.TimeoutExpired):
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise


def expected_candidate(path: Path, workspace: str, fingerprint: Fingerprint) -> str:
    """Fail closed if the working tree has drifted since approval."""
    expected = path.read_text().strip()
    if (
        not re.fullmatch(r"[a-f0-9]{64}", expected)
        or fingerprint(workspace) != expected
    ):
        raise ValueError("candidate_changed: Restore the candidate or start a new run.")
    return expected


def validate_receipt(
    receipt: dict,
    profile: str,
    workspace: str,
    fingerprint: Fingerprint,
    require_pass: bool,
) -> None:
    """Validate the receipt and require a current passing verdict when committing."""
    if not isinstance(receipt, dict) or receipt.get("schema") != SCHEMA:
        raise ValueError("invalid verification receipt")
    if profile == "off" and receipt == {"schema": SCHEMA, "status": "unmanaged"}:
        return
    if profile != "managed" or receipt.get("status") not in ("passed", "not_passed"):
        raise ValueError("missing or invalid managed verification verdict")
    if receipt.get("candidate") != fingerprint(workspace):
        raise ValueError("candidate_changed: Verification evidence is stale.")
    if require_pass and receipt["status"] != "passed":
        raise ValueError("managed verification did not pass")


def main() -> int:
    """Capture, verify, or enforce the approved candidate according to the step."""
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("readiness", "capture", "verify", "commit"))
    parser.add_argument("profile", choices=("off", "managed"))
    parser.add_argument("workspace")
    parser.add_argument("fingerprint_script")
    parser.add_argument("--expected", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--contract")
    parser.add_argument("--verifier")
    parser.add_argument("--timeout", type=float)
    args = parser.parse_args()
    try:
        fingerprint = fingerprint_function(args.fingerprint_script)
        if args.phase == "capture":
            value = (
                fingerprint(args.workspace)
                if args.profile == "managed"
                else "unmanaged"
            )
            args.expected.write_text(value + "\n")
            return 0
        if args.phase == "commit":
            approved = json.loads(args.receipt.read_text())
            if approved["route"] != "passed":
                raise ValueError("OpenSpec did not pass")
            validate_receipt(
                approved["receipt"], args.profile, args.workspace, fingerprint, True
            )
            if args.profile == "managed" and approved["receipt"][
                "candidate"
            ] != expected_candidate(args.expected, args.workspace, fingerprint):
                raise ValueError(
                    "verification receipt does not match the approved candidate"
                )
            return 0
        receipt = {"schema": SCHEMA, "status": "unmanaged"}
        if args.profile == "managed":
            candidate = None
            if args.phase == "verify":
                candidate = expected_candidate(
                    args.expected, args.workspace, fingerprint
                )
            parse_result = runpy.run_path(args.contract)["parse_result"]
            result = parse_result(
                run_verifier(
                    [sys.executable, "-I", args.verifier, args.phase],
                    args.workspace,
                    args.timeout,
                )
            )
            if result["status"] == "failed" or (
                args.phase == "readiness" and result["status"] != "passed"
            ):
                raise ValueError(
                    result.get("diagnostic", "Inspect the verifier setup and retry.")
                )
            if args.phase == "verify":
                expected_candidate(args.expected, args.workspace, fingerprint)
                receipt = {"schema": SCHEMA, "candidate": candidate, **result}
        if args.phase in {"verify", "readiness"}:
            args.receipt.write_text(json.dumps(receipt, ensure_ascii=False) + "\n")
        return 0
    except subprocess.TimeoutExpired:
        print(
            "Verification failed: verifier_timeout: Resolve the timeout and retry.",
            file=sys.stderr,
        )
    except (OSError, subprocess.SubprocessError):
        print(
            "Verification failed: Inspect the local prerequisites and retry.",
            file=sys.stderr,
        )
    except (ValueError, KeyError, TypeError) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
