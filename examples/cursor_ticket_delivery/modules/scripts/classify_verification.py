#!/usr/bin/env python3
"""Fail closed when a pre-commit OpenSpec report cannot safely be routed."""

from __future__ import annotations

import json
import re
import runpy
import subprocess
import sys
from pathlib import Path, PurePosixPath

START = "<!-- verification-findings:start -->"
END = "<!-- verification-findings:end -->"
DOCUMENTS = {
    "approved_plan",
    "approved_change",
    "approved_notes",
    "approved_summary",
    "approved_pr_body",
}
KINDS = {"implementation", "verification_blocker", "inconclusive"}


def classify(passed: bool, report: str) -> str:
    """Classify a verdict and report, raising ValueError on ambiguity."""
    if report.count(START) != 1 or report.count(END) != 1:
        raise ValueError("expected exactly one findings block")
    match = re.search(
        r"(?m)^" + re.escape(START) + r"\s*\n(.*?)\n" + re.escape(END) + r"\s*$",
        report,
        re.DOTALL,
    )
    if not match:
        raise ValueError("findings block markers must be on separate lines")

    def unique_pairs(pairs: list[tuple[str, object]]) -> dict:
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate findings field")
            result[key] = value
        return result

    try:
        findings = json.loads(match.group(1), object_pairs_hook=unique_pairs)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError("findings block is not valid JSON") from error
    if not isinstance(findings, list) or len(findings) > 8:
        raise ValueError("findings must be an array of at most eight objects")
    for item in findings:
        if not isinstance(item, dict) or set(item) != {"kind", "location", "reason"}:
            raise ValueError(
                "each finding must contain exactly kind, location and reason"
            )
        if any(
            not isinstance(item[k], str)
            or not item[k].strip()
            or item[k] != item[k].strip()
            for k in item
        ):
            raise ValueError(
                "finding fields must be nonempty strings without surrounding whitespace"
            )
        if item["kind"] not in KINDS:
            raise ValueError("unknown finding kind")
        if item["kind"] == "implementation":
            location = item["location"]
            path = PurePosixPath(location)
            if location not in DOCUMENTS and (
                path.is_absolute()
                or any(part in {"", ".", ".."} for part in location.split("/"))
                or "\\" in location
                or ":" in location
                or location.startswith("~")
            ):
                raise ValueError(
                    "implementation location must be a repository-relative path "
                    "or approved document"
                )
    if passed and not findings:
        return "passed"
    if (
        not passed
        and findings
        and all(item["kind"] == "implementation" for item in findings)
    ):
        return "remediate"
    raise ValueError(
        "verdict and findings are contradictory, empty, blocked or inconclusive"
    )


def main(args: list[str]) -> int:
    """Read the managed report and emit the route, or an actionable failure."""
    try:
        if len(args) != 8 or args[0] not in {"passed=true", "passed=false"}:
            raise ValueError("invalid OpenSpec passed Boolean")
        report = Path(args[1]).read_text(encoding="utf-8")
        route = classify(args[0] == "passed=true", report)
        receipt = json.loads(Path(args[2]).read_text(encoding="utf-8"))
        managed = runpy.run_path(args[5])
        fingerprint = managed["fingerprint_function"](args[6])
        managed["validate_receipt"](
            receipt, args[3], args[4], fingerprint, route == "passed"
        )
        Path(args[7]).write_text(
            json.dumps({"route": route, "receipt": receipt}, sort_keys=True) + "\n"
        )
        sys.stdout.write(route)
        return 0
    except (ValueError, OSError, UnicodeError, subprocess.SubprocessError) as error:
        print(
            f"Verification cannot be routed: {error}. Inspect the managed validation "
            "report and resolve the finding or prerequisite; retrying this "
            "classifier does not rerun OpenSpec.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
