"""Readiness validation, command boundaries and sanitized diagnostics."""

import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


PATH = Path(__file__).resolve().parents[1] / "modules/scripts/managed_verification.py"
SPEC = importlib.util.spec_from_file_location("managed_verification", PATH)
managed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(managed)


class ReadinessTest(unittest.TestCase):
    """Check each supported readiness outcome without invoking real Docker."""

    def test_off_and_invalid_inputs_never_invoke_tools(self):
        with patch.object(managed.subprocess, "run") as run:
            managed.probe("off", "", "/workspace")
            for profile, image in (
                ("bad", "image"),
                ("docker_make", ""),
                ("docker_make", "-bad"),
                ("docker_make", "https://user:secret@example.org/x"),
            ):
                with self.subTest(profile=profile, image=image), self.assertRaises(
                    SystemExit
                ):
                    managed.probe(profile, image, "/workspace")
            run.assert_not_called()

    def test_ready_uses_fixed_vectors_and_workspace(self):
        with patch.object(
            managed.subprocess,
            "run",
            return_value=subprocess.CompletedProcess([], 0, stderr=b""),
        ) as run:
            managed.probe("docker_make", "registry.example.org/base:1", "/workspace")
        self.assertEqual(
            [call.args[0] for call in run.call_args_list],
            [
                ["docker", "info"],
                ["docker-compose", "version"],
                ["docker", "manifest", "inspect", "registry.example.org/base:1"],
            ],
        )
        self.assertTrue(
            all(
                call.kwargs["cwd"] == "/workspace" and call.kwargs["timeout"] == 30
                for call in run.call_args_list
            )
        )

    def test_failures_are_classified_and_output_is_sanitized(self):
        success = subprocess.CompletedProcess([], 0, stderr=b"")
        for prefix, failure, reason in (
            ([], FileNotFoundError(), "missing_tool"),
            (
                [],
                subprocess.CompletedProcess([], 1, stderr=b"Cannot connect secret"),
                "daemon_unreachable",
            ),
            (
                [success, success],
                subprocess.CompletedProcess([], 1, stderr=b"403 forbidden secret"),
                "registry_denied",
            ),
            (
                [success, success],
                subprocess.CompletedProcess([], 1, stderr=b"manifest unknown secret"),
                "manifest_unavailable",
            ),
            ([], subprocess.TimeoutExpired("docker", 30), "probe_failure"),
            ([], subprocess.CompletedProcess([], 1, stderr=b"secret"), "probe_failure"),
        ):
            with self.subTest(reason=reason), patch.object(
                managed.subprocess, "run", side_effect=[*prefix, failure]
            ), patch("sys.stderr") as stderr, self.assertRaises(SystemExit):
                managed.probe("docker_make", "image:1", "/workspace")
            text = "".join(call.args[0] for call in stderr.write.call_args_list)
            self.assertIn(reason, text)
            self.assertNotIn("secret", text)


if __name__ == "__main__":
    unittest.main()
