#!/usr/bin/env python3
"""Capture remediation evidence and reject byte-identical review submissions."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

DOCUMENTS = ("notes", "summary", "pr_body")


def snapshot(workspace: str, script: str, paths: list[Path]) -> dict:
    """Record candidate and reviewable content identities, independent of revisions."""
    candidate = runpy.run_path(script)
    files = candidate["inventory"](workspace)
    return {
        "files": files,
        "candidate": candidate["identity"](files),
        "documents": {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in zip(DOCUMENTS, paths, strict=True)
        },
    }


def findings(report: Path) -> list[dict]:
    """Read the findings block already validated by the OpenSpec classifier."""
    text = report.read_text().split("<!-- verification-findings:start -->", 1)[1]
    return json.loads(text.split("<!-- verification-findings:end -->", 1)[0])


def summary(baseline: dict, current: dict) -> dict:
    """Report changed paths and content; fail before review if neither changed."""
    if not baseline:
        return {"status": "initial_implementation"}
    changed = {}
    for field in ("files", "documents"):
        old, new = baseline[field], current[field]
        changes = sorted(
            name for name in old.keys() | new.keys() if old.get(name) != new.get(name)
        )
        changed[field] = changes
    if not any(changed.values()):
        raise ValueError(
            "remediation_no_progress: Candidate and review documents are unchanged."
        )
    return {
        "attempt": baseline["attempt"],
        "cap": baseline["cap"],
        "triggering_findings": baseline["findings"],
        "changed_paths": changed["files"][:100],
        "changed_path_count": len(changed["files"]),
        "changed_documents": changed["documents"],
        "previous_check_status": baseline["check_status"],
        "current_check_status": "pending_after_approval",
    }


def main() -> int:
    """Write the dispatch record or review summary to staged managed documents."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="phase", required=True)
    for phase in ("start", "summary"):
        command = commands.add_parser(phase)
        command.add_argument("workspace")
        command.add_argument("fingerprint")
        command.add_argument("baseline", type=Path)
        command.add_argument("documents", type=Path, nargs=3)
        if phase == "start":
            command.add_argument("counter", type=Path)
            command.add_argument("cap", type=int)
            command.add_argument("report", type=Path)
            command.add_argument("receipt", type=Path)
        else:
            command.add_argument("output", type=Path)
    exhaust = commands.add_parser("exhaustion")
    exhaust.add_argument("route")
    exhaust.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        if args.phase == "exhaustion":
            if args.route != "passed":
                raise ValueError(
                    "remediation_exhausted: " + json.dumps(findings(args.report))
                )
            return 0
        if args.phase == "start":
            state = json.loads(args.counter.read_text())
            attempt = state["attempt"]
            if (
                set(state) != {"attempt"}
                or type(attempt) is not int
                or not 0 <= attempt <= 5
            ):
                raise ValueError("invalid remediation counter")
            if not 1 <= args.cap <= 5:
                raise ValueError("remediation cap must be between 1 and 5")
            unresolved = findings(args.report)
            if attempt >= args.cap:
                raise ValueError("remediation_exhausted: " + json.dumps(unresolved))
            current = snapshot(args.workspace, args.fingerprint, args.documents)
            current.update(
                attempt=attempt + 1,
                cap=args.cap,
                findings=unresolved,
                check_status=json.loads(args.receipt.read_text())["status"],
            )
            args.baseline.write_text(json.dumps(current, sort_keys=True) + "\n")
            args.counter.write_text(json.dumps({"attempt": attempt + 1}) + "\n")
        else:
            baseline = json.loads(args.baseline.read_text())
            current = (
                snapshot(args.workspace, args.fingerprint, args.documents)
                if baseline
                else {}
            )
            args.output.write_text(
                json.dumps(summary(baseline, current), indent=2) + "\n"
            )
        return 0
    except (IndexError, KeyError, ValueError) as error:
        print(error, file=sys.stderr)
    except (OSError, subprocess.SubprocessError):
        print("Could not capture remediation evidence.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
