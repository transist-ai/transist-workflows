"""Exercise verifier process, candidate, and project adapter boundaries."""

from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "modules/scripts"
managed = runpy.run_path(str(SCRIPTS / "managed_verification.py"))
device = runpy.run_path(str(SCRIPTS / "device_hub_verifier.py"))["verify"]
fingerprint = runpy.run_path(str(SCRIPTS / "candidate_fingerprint.py"))["fingerprint"]


class ManagedVerificationTest(unittest.TestCase):
    def test_process_boundary(self) -> None:
        run = managed["run_verifier"]
        with tempfile.TemporaryDirectory() as workspace:
            self.assertEqual(
                run([sys.executable, "-c", 'print("ok")'], workspace, 5), b"ok\n"
            )
            for script, timeout, pattern in (
                ("raise SystemExit(2)", 5, "process failed"),
                ("print('x' * 4097)", 5, "output limit"),
                ("import time; time.sleep(10)", 0.05, "verifier_timeout"),
            ):
                with self.subTest(script=script), self.assertRaisesRegex(
                    ValueError, pattern
                ):
                    run([sys.executable, "-c", script], workspace, timeout)

    def test_candidate_guard_and_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text("ignored\n")
            tracked = root / "tracked"
            tracked.write_text("baseline")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            baseline = fingerprint(workspace)
            expected = root / ".git/expected"
            expected.write_text(baseline)
            (root / "ignored").write_text("not candidate content")
            self.assertEqual(
                managed["expected_candidate"](expected, workspace, fingerprint),
                baseline,
            )
            receipt = {
                "schema": managed["SCHEMA"],
                "candidate": baseline,
                "status": "passed",
            }
            validate = managed["validate_receipt"]
            validate(receipt, "managed", workspace, fingerprint, True)
            validate(
                {**receipt, "status": "not_passed"},
                "managed",
                workspace,
                fingerprint,
                False,
            )
            for evidence in ({}, {**receipt, "status": "not_passed"}):
                with self.assertRaises(ValueError):
                    validate(evidence, "managed", workspace, fingerprint, True)
            tracked.chmod(0o755)
            with self.assertRaisesRegex(ValueError, "candidate_changed"):
                managed["expected_candidate"](expected, workspace, fingerprint)
            tracked.chmod(0o644)
            (root / "untracked").write_text("new candidate content")
            with self.assertRaisesRegex(ValueError, "candidate_changed"):
                validate(receipt, "managed", workspace, fingerprint, True)

    def test_device_hub_adapter_stops_at_first_negative_check(self) -> None:
        image = "registry.example.org/base:1"
        with patch.dict(device.__globals__) as scope:
            calls = []

            def invoke(argv: list[str], timeout: int) -> tuple[int, bytes]:
                calls.append((argv, timeout))
                return (
                    (2, b"private lint output")
                    if argv == ["make", "lint"]
                    else (0, b"")
                )

            scope["command"] = invoke
            self.assertEqual(
                device("verify", image),
                {"status": "not_passed", "diagnostic": "make lint did not pass."},
            )
            self.assertEqual(
                [args for args, _ in calls if args[0] == "make"],
                [["make", "format"], ["make", "lint"]],
            )
            self.assertEqual(calls[2], (["docker", "manifest", "inspect", image], 30))

    def test_device_hub_adapter_reports_registry_failure_without_raw_output(
        self,
    ) -> None:
        with patch.dict(device.__globals__) as scope:
            scope["command"] = lambda argv, _: (
                (1, b"403 private value") if argv[1] == "manifest" else (0, b"")
            )
            result = device("readiness", "registry.example.org/base:1")
            self.assertEqual(result["status"], "failed")
            self.assertIn("registry_denied", result["diagnostic"])
            self.assertNotIn("private value", result["diagnostic"])
