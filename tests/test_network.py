"""Offline tests for the managed network gate."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_network as net  # noqa: E402
import check_examples as examples  # noqa: E402


class NetworkTests(unittest.TestCase):
    """Keep the catalog and CLI checks independent of installed plugins."""

    def test_fixture_grants_refuse_wider_policy(self) -> None:
        """Reject extra authority even if a runtime suggests it."""
        report = {
            "report": {
                "policy_suggestion": {
                    "grant_sets": {
                        "other": {
                            "capabilities": [
                                {
                                    "capability": "network",
                                    "operations": ["tunnel"],
                                    "resource": "https://other.invalid:443",
                                }
                            ]
                        }
                    }
                }
            }
        }
        with self.assertRaisesRegex(examples.CheckError, "unreviewed"):
            examples.fixture_grants("edge_fault_advisory", ROOT, report)

    def test_inheritance_and_branches(self) -> None:
        """Check both sibling targets, repeated module calls and terminal cleanup."""
        source = ROOT / "examples/cursor_ticket_delivery/workflow.yaml"
        graph = net.calls(source)
        self.assertFalse(net.blockers(graph))
        offline = {s for s, c in graph.items() if c.network["mode"] == "none"}
        for name in ("create_branch_from_trunk", "create_branch_from_pr_base"):
            self.assertTrue(any(f"'{name}'" in site for site in offline))
        self.assertEqual(
            {
                c.path
                for c in graph.values()
                if "/cleanup/" in c.path and c.network["mode"] == "managed"
            },
            {"root/cleanup/sync_trunk_branch"},
        )
        self.assertEqual(sum("'run_verifier'" in site for site in offline), 3)
        self.assertTrue(
            any(
                "validation_remediation_loop" in s and "'run_verifier'" in s
                for s in offline
            )
        )

    def test_supported_modes_and_unsafe_overrides(self) -> None:
        """Allow HTTP filtering and narrower process access; reject unrestricted."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workflow.yaml"
            for adapter in ("http", "process", "mcp"):
                base = net.PROBE.replace("ADAPTER", adapter)
                path.write_text(base)
                self.assertEqual(bool(net.blockers(net.calls(path))), adapter != "http")
                base = base.split("    network:")[0]
                for mode in ("none", "loopback"):
                    path.write_text(base + f"    network: {{mode: {mode}}}\n")
                    self.assertFalse(net.blockers(net.calls(path)))
                for bad in ("any", "unrestricted"):
                    path.write_text(base + f"    network: {{mode: {bad}}}\n")
                    with self.assertRaisesRegex(ValueError, "unsafe"):
                        net.calls(path)

    def test_step_only_https(self) -> None:
        """Reject inherited authority, wrong adapters, ports and redirects."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workflow.yaml"
            base = net.PROBE.replace("ADAPTER", "process").replace(
                "allowlist", "managed"
            )
            for source in (
                base + "network: {mode: none}\n",
                base.replace("process:", "http:"),
                base.replace("443", "8443"),
                base.replace("true", "false"),
                base.replace("true", "true, max_redirects: 1"),
                base.split("    network:")[0],
            ):
                path.write_text(source)
                with self.assertRaises(ValueError):
                    net.calls(path)

    def test_profile_cannot_hide_any(self) -> None:
        """Check action-bound profile policy before applying workflow defaults."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workflow.yaml"
            source = net.PROBE.replace("ADAPTER", "process").replace(
                "steps:",
                "profiles:\n  local:\n    uses: process:probe/send\n"
                "    network: {mode: any}\nsteps:",
            )
            path.write_text(source + "    profile: local\n")
            with self.assertRaisesRegex(ValueError, "unsafe"):
                net.calls(path)

    def test_loopback_widening(self) -> None:
        """Guard supported calls even when the blocker count remains zero."""
        name = "approved_draft_publication"
        graph = net.calls(
            ROOT / "tests/fixtures/conversational_authoring" / name / "workflow.yaml"
        )
        net.ratchet(name, graph)
        call = next(c for c in graph.values() if c.path.endswith("/compose"))
        call.network["allow_ports"].append(8443)
        with self.assertRaisesRegex(ValueError, "baseline mismatch"):
            net.ratchet(name, graph)

    def test_exact_baseline(self) -> None:
        """Reject a changed destination, swapped action or stale exception."""
        name = "edge_fault_advisory"
        graph = net.calls(ROOT / "examples" / name / "workflow.yaml")
        site, call = next(
            (s, c) for s, c in graph.items() if c.network["mode"] == "managed"
        )
        net.ratchet(name, graph)
        for changed in (
            {},
            {
                **graph,
                site: call._replace(
                    network=dict(call.network, allow_hosts=["other.invalid"])
                ),
            },
            {**graph, site: call._replace(action="process:other/chat")},
            {**graph, site + "other": call},
        ):
            with self.assertRaisesRegex(ValueError, "baseline mismatch"):
                net.ratchet(name, changed)

    def test_device_health_network_inventory(self) -> None:
        """Require one offline device call and reject network authority changes."""
        name = "device_health"
        graph = net.calls(ROOT / "examples" / name / "workflow.yaml")
        self.assertEqual(
            list(graph.values()),
            [
                net.Call(
                    "root/steps/health",
                    "process:device/health",
                    {"mode": "none", "tls_required": False, "max_redirects": 0},
                )
            ],
        )
        net.ratchet(name, graph)
        next(iter(graph.values())).network["mode"] = "loopback"
        with self.assertRaisesRegex(ValueError, "baseline mismatch"):
            net.ratchet(name, graph)

    def test_step_four_networks_match_reviewed_baselines(self) -> None:
        """Keep both new graphs offline and reject changes to the baselines."""
        for name, actions in (
            ("device_diagnostics", ["health", "diagnose"]),
            ("device_approval", ["diagnose", "restart_service", "verify_health"]),
        ):
            with self.subTest(example=name):
                graph = net.calls(ROOT / "examples" / name / "workflow.yaml")
                self.assertEqual(
                    [call.action for call in graph.values()],
                    [f"process:device/{action}" for action in actions],
                )
                self.assertTrue(
                    all(call.network["mode"] == "none" for call in graph.values())
                )
                net.ratchet(name, graph)
                next(iter(graph.values())).network["mode"] = "loopback"
                with self.assertRaisesRegex(ValueError, "baseline mismatch"):
                    net.ratchet(name, graph)

    def test_step_five_networks_match_reviewed_baselines(self) -> None:
        """Pin every offline action and reject a network policy change."""
        for name, actions in (
            (
                "device_recovery",
                ["diagnose", "restart_service", "verify_health", "report"],
            ),
            ("device_evidence", ["diagnose", "report"]),
        ):
            with self.subTest(example=name):
                graph = net.calls(ROOT / "examples" / name / "workflow.yaml")
                self.assertEqual(
                    [call.action for call in graph.values()],
                    [f"process:device/{action}" for action in actions],
                )
                self.assertTrue(
                    all(call.network["mode"] == "none" for call in graph.values())
                )
                net.ratchet(name, graph)
                next(iter(graph.values())).network["mode"] = "loopback"
                with self.assertRaisesRegex(ValueError, "baseline mismatch"):
                    net.ratchet(name, graph)

    def test_catalog_inventory_matches_network_baselines(self) -> None:
        """Every maintained example has one network baseline."""
        self.assertEqual(set(net.KNOWN) - net.FIXTURES, net.EXAMPLES)

    def test_unexpected_runtime_results(self) -> None:
        """Reject older runtime success, unrelated errors and extra diagnostics."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "workflow.yaml"
            source.write_text(net.PROBE.replace("ADAPTER", "process"))
            self._check_diagnostics(source)

    def _check_diagnostics(self, source: Path) -> None:
        graph = net.calls(source)
        diagnostic = (
            "Error: command dispatch failed\nCaused by:\n"
            "  1 workflow validation error(s):\n"
            f"  1. {next(iter(net.blockers(graph)))}: {net.HINT}\n"
        )
        for code, error in ((0, ""), (1, "other"), (1, diagnostic + "extra")):
            result = subprocess.CompletedProcess([], code, "", error)
            with patch.object(subprocess, "run", return_value=result) as run:
                with self.assertRaisesRegex(ValueError, "exact #117"):
                    net.explain(Path("/bin/transist"), source, graph)
                args = run.call_args.args[0]
                self.assertEqual(args[1:3], ["workflows", "explain"])
                self.assertEqual(
                    args[args.index("--home") + 1].parent, run.call_args.kwargs["cwd"]
                )
                self.assertNotIn("TRANSIST_HOME", run.call_args.kwargs["env"])


if __name__ == "__main__":
    unittest.main()
