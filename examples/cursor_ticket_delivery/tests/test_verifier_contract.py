"""Validate the external verifier contract independently of its implementation."""

import importlib.util
from pathlib import Path
import unittest


PATH = Path(__file__).resolve().parents[1] / "modules/scripts/verifier_contract.py"
SPEC = importlib.util.spec_from_file_location("verifier_contract", PATH)
contract = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(contract)


class VerifierContractTest(unittest.TestCase):
    def test_accepts_each_status_and_optional_diagnostic(self):
        for status in ("passed", "not_passed", "failed"):
            with self.subTest(status=status):
                self.assertEqual(
                    contract.parse_result(
                        (
                            '{"status":"' + status + '","diagnostic":"Check setup"}'
                        ).encode()
                    ),
                    {"status": status, "diagnostic": "Check setup"},
                )

    def test_rejects_ambiguous_oversized_or_malformed_results(self):
        for raw in (
            b"",
            b"\xff",
            b"[]",
            b"{}",
            b'{"status":"unknown"}',
            b'{"status":"passed","status":"failed"}',
            b'{"status":"passed","extra":true}',
            b'{"status":"failed","diagnostic":"line\\nbreak"}',
            b'{"status":"failed","diagnostic":""}',
            b'{"status":"failed","diagnostic":"\\ud800"}',
            b'{"status":"failed","diagnostic":"' + b"x" * 513 + b'"}',
            b" " * (contract.MAX_RESULT_BYTES + 1),
        ):
            with self.subTest(raw=raw[:60]), self.assertRaises(ValueError):
                contract.parse_result(raw)


if __name__ == "__main__":
    unittest.main()
