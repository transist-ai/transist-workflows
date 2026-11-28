"""Exercise pre-commit verdict routing and malformed model output."""

import importlib.util
import json
import io
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = (
    Path(__file__).resolve().parents[1] / "modules/scripts/classify_verification.py"
)
spec = importlib.util.spec_from_file_location("classify_verification", SCRIPT)
classifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(classifier)


def report(findings: object) -> str:
    """Build the same delimited Markdown report consumed by the classifier."""
    return f"# Report\n{classifier.START}\n{json.dumps(findings)}\n{classifier.END}\n"


class VerificationRoutingTests(unittest.TestCase):
    def test_pass_and_implementation(self) -> None:
        self.assertEqual(classifier.classify(True, report([])), "passed")
        for location in ("src/example.py", "approved_change"):
            finding = {
                "kind": "implementation",
                "location": location,
                "reason": "Mismatch",
            }
            self.assertEqual(classifier.classify(False, report([finding])), "remediate")

    def test_blocked_mixed_empty_and_contradictory(self) -> None:
        issue = {"kind": "implementation", "location": "src/a", "reason": "Mismatch"}
        blocker = {
            "kind": "verification_blocker",
            "location": "docker",
            "reason": "Unavailable",
        }
        for verdict, findings in (
            (False, [blocker]),
            (False, [issue, blocker]),
            (False, []),
            (True, [issue]),
        ):
            with self.subTest(verdict=verdict, findings=findings), self.assertRaises(
                ValueError
            ):
                classifier.classify(verdict, report(findings))

    def test_malformed_and_unsafe_locations(self) -> None:
        bad_reports = [
            "",
            report([]) + report([]),
            f"{classifier.START}\n{{bad\n{classifier.END}",
            report([{}]),
            report([{"kind": "inconclusive", "location": "x", "reason": ""}]),
            report(
                [{"kind": "implementation", "location": "../outside", "reason": "x"}]
            ),
            report(
                [{"kind": "implementation", "location": "/etc/passwd", "reason": "x"}]
            ),
            report(
                [{"kind": "implementation", "location": "src/x", "reason": "x"}] * 9
            ),
            f'{classifier.START}\n[{{"kind":"implementation",'
            f'"kind":"inconclusive","location":"a","reason":"x"}}]\n'
            f"{classifier.END}",
        ]
        for value in bad_reports:
            with self.subTest(value=value), self.assertRaises(ValueError):
                classifier.classify(False, value)

    def test_classifier_requires_complete_checks_and_records_pass(self) -> None:
        managed = SCRIPT.with_name("managed_verification.py")
        fingerprint = SCRIPT.with_name("candidate_fingerprint.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", directory], check=True)
            (root / "file").write_text("candidate")
            fp = runpy.run_path(str(fingerprint))["fingerprint"](directory)
            receipt = {
                "schema": "transist.verification.v1",
                "status": "passed",
                "candidate": fp,
            }
            # Managed documents live outside the candidate in production.
            with tempfile.TemporaryDirectory() as documents:
                report_path, receipt_path, approved = (
                    Path(documents) / name for name in ("report", "receipt", "approved")
                )
                report_path.write_text(report([]))

                def invoke():
                    return classifier.main(
                        [
                            "passed=true",
                            str(report_path),
                            str(receipt_path),
                            "managed",
                            directory,
                            str(managed),
                            str(fingerprint),
                            str(approved),
                        ]
                    )

                receipt_path.write_text(json.dumps(receipt))
                with patch("sys.stdout", new_callable=io.StringIO):
                    self.assertEqual(invoke(), 0)
                self.assertEqual(json.loads(approved.read_text())["route"], "passed")
                approved.unlink()
                receipt["status"] = "not_passed"
                receipt_path.write_text(json.dumps(receipt))
                with patch("sys.stderr", new_callable=io.StringIO):
                    self.assertEqual(invoke(), 1)
                self.assertFalse(approved.exists())


if __name__ == "__main__":
    unittest.main()
