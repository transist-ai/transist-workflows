"""Verify the encoded Jira attachment budget and lossless projection."""

import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_attachments import parse_limit, project  # noqa: E402


class AttachmentContextTests(unittest.TestCase):
    def test_limit_is_a_positive_integer_at_most_256_kib(self) -> None:
        for value in ("0", "-1", "1.5", "true", "262145", "1e5"):
            with self.subTest(value=value), self.assertRaisesRegex(
                ValueError, "jira_attachment_context_max_bytes"
            ):
                parse_limit(value)
        self.assertEqual(parse_limit("131072"), 131072)
        self.assertEqual(parse_limit("262144"), 262144)

    def test_exact_encoded_boundary_and_combined_overflow(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            tree = root / "attachments"
            tree.mkdir()
            members = {"ticket.txt": b"a" * 101353, "manifest.json": b'{"ok":true}'}
            for name, value in members.items():
                (tree / name).write_bytes(value)
            output = root / "context.json"
            with self.assertRaisesRegex(ValueError, "encoded bytes"):
                project(tree, output, 131072)
            self.assertFalse(output.exists())
            project(tree, output, 163840)
            expected = output.read_bytes()
            decoded = json.loads(expected)
            self.assertEqual(decoded["encoding"], "base64")
            self.assertEqual(
                {
                    name: base64.b64decode(value)
                    for name, value in decoded["members"].items()
                },
                members,
            )
            output.unlink()
            with self.assertRaisesRegex(ValueError, f"{len(expected)} encoded bytes"):
                project(tree, output, len(expected) - 1)
            self.assertFalse(output.exists())
            project(tree, output, len(expected))
            self.assertEqual(output.read_bytes(), expected)
