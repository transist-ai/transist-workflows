"""Exercise byte-based remediation progress independently of revision IDs."""

from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "modules/scripts"
PROGRESS = runpy.run_path(str(SCRIPTS / "remediation_progress.py"))


class RemediationProgressTest(unittest.TestCase):
    def test_changes_and_identical_rewrites(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "-q", folder], check=True)
            paths = [root / ".git" / name for name in ("notes", "title", "body")]
            source = root / "source.txt"
            source.write_text("old")
            for path in paths:
                path.write_text("original")

            def snapshot() -> dict:
                return PROGRESS["snapshot"](
                    folder, str(SCRIPTS / "candidate_fingerprint.py"), paths
                )

            issue = {
                "location": "source.txt",
                "kind": "implementation",
                "reason": "diff",
            }
            baseline = snapshot() | {
                "attempt": 1,
                "cap": 5,
                "findings": [issue],
                "check_status": "unmanaged",
            }
            for path in paths:
                path.write_text("original")
            with self.assertRaisesRegex(ValueError, "remediation_no_progress"):
                PROGRESS["summary"](baseline, snapshot())
            source.write_text("new")
            paths[0].write_text("revised")
            summary = PROGRESS["summary"](baseline, snapshot())
            self.assertEqual(summary["changed_paths"], ["source.txt"])
            self.assertEqual(summary["changed_documents"], ["notes"])
            self.assertEqual(summary["triggering_findings"], [issue])
