"""Exercise pre-commit verdict routing and malformed model output."""

import importlib.util
import json
from pathlib import Path
import unittest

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


if __name__ == "__main__":
    unittest.main()
