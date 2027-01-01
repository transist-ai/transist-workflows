#!/usr/bin/env python3
"""Check explicit catalog policies and managed tunnel pairs without dispatch."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import NamedTuple

from check_examples import (
    VERSION,
    check_version,
    contained_file,
    inspect_graph,
    isolated_environment,
    load_yaml,
)
from check_public_snapshot import EXAMPLES

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = {
    "diagnostic_advisory",
    "approved_draft_publication",
    "two_approval_revision",
}
# Managed count and SHA-256 of every expanded call, including offline actions.
KNOWN = {
    "device_recovery": (
        0,
        "584a99f9949dce4db1c707ac837ea37e6a9e1564c19bb2ba2cad925d84c073af",
    ),
    "device_evidence": (
        0,
        "986467a29c245461aa4a33f3f52c85c614a3dd6de34bb2934b13ae0032f8e9b0",
    ),
    "device_diagnostics": (
        0,
        "4fdfc2902ff1fbc78c46e5ee4b04d2b177ad5d1157c613657fd9d6e5e0c857fb",
    ),
    "device_approval": (
        0,
        "e6445174474dbef5f38e4de232ff372edfb898b2a2a2e727773068d718498d01",
    ),
    "ai_agent_plugins_canary": (
        6,
        "47dfb2ee85014f56124b94afa969bac41ecbbe99beeeaf40b55d6ab58db1d541",
    ),
    "cursor_ticket_delivery": (
        35,
        "9583fee05d4cd5f7be1fe2de1ea1f752d71cfe2064422f63a3dfd2fe4d8500dc",
    ),
    "device_health": (
        0,
        "d2cad403ef6d227f85c9a441ac360c27551cad02f936f6fda4a9de1d73bfe328",
    ),
    "edge_fault_advisory": (
        1,
        "29baedfbd0c3a7e8a5ef38f6f7e65957a31cb1313f2889a5bdd79a636a3e10a9",
    ),
    "hotfix_ticket_delivery": (
        25,
        "cac6f3a4643e9674a90eb603a9161e5aa3921d0c6b41bcb796ddfbcf83307f22",
    ),
    "approved_draft_publication": (
        0,
        "3fbdcfb184710e3bbb2f5d949ba48145cc9b9af605ea35106a1f778d4fb0ac9e",
    ),
    "diagnostic_advisory": (
        0,
        "b8ee7ca0e9135a06f2549be9aff05aba498f97a9e3c70c8075855606938ef0b2",
    ),
    "two_approval_revision": (
        0,
        "0469626da21b8a45d9fafc27f98325672ea491eb0092fe94b6c164e79a15f80b",
    ),
}
HINT = (
    "network_allowlist_unsupported: use HTTP for destination filtering, "
    "none for no outbound access, or loopback for loopback only"
)
PROBE = """schema: transist.flow.v1
id: probe
version: 0.1.0
plugins: {probe: 0.1.0}
steps:
  - id: send
    uses: ADAPTER:probe/send
    with: {}
    network: {mode: allowlist, allow_hosts: [example.invalid],
              allow_ports: [443], tls_required: true}
"""

DOCUMENT_PROBE = """schema: transist.flow.v1
id: probe
version: 0.1.0
plugins: {probe: 0.1.0}
documents:
  note: {kind: file, max_bytes: 64, initial: synthetic}
steps:
  - id: send
    uses: ADAPTER:probe/send
    network: {mode: none}
    with: {path: {$document: note, access: read}}
"""


class Call(NamedTuple):
    """An expanded invoke with its explanation path and effective authority."""

    path: str
    action: str
    network: dict


Calls = dict[str, Call]


def policy(action: str, value: dict | None) -> dict:
    """Require a complete invoke policy; normalize only the runtime's defaults."""
    if not isinstance(value, dict) or value.get("mode") not in {
        "none",
        "loopback",
        "allowlist",
        "managed",
    }:
        raise ValueError("missing or unsafe network mode")
    result = {"tls_required": False, "max_redirects": 0, **value}
    if result["mode"] == "managed":
        hosts = result.get("allow_hosts")
        if (
            not action.startswith(("process:", "mcp:"))
            or not isinstance(hosts, list)
            or not hosts
            or len(set(hosts)) != len(hosts)
            or result.get("allow_ports") != [443]
            or result["tls_required"] is not True
            or result["max_redirects"] != 0
        ):
            raise ValueError("expected explicit managed HTTPS destinations on port 443")
        result["allow_hosts"] = sorted(hosts)
    return result


def calls(source: Path) -> Calls:
    """Expand each module call and all branch targets, including cleanup."""
    inspect_graph(source)
    result: Calls = {}

    def visit(path: Path, prefix: str, scope: str) -> None:
        doc = load_yaml(path)
        if "network" in doc or any(
            "network" in profile for profile in doc.get("profiles", {}).values()
        ):
            raise ValueError("unsafe inherited network policy")
        for section in ("steps", "cleanup"):
            for index, step in enumerate(doc.get(section, [])):
                # Branches and loops reference sibling steps in this schema.
                for block, field in (("if", "then"), ("if", "else"), ("loop", "body")):
                    for target in step.get(block, {}).get(field, []):
                        if set(target) != {"ref"}:
                            raise ValueError("expected a sibling step reference")
                if "network" in step and "uses" not in step:
                    raise ValueError("network policy outside an invoke")
                name = step["id"]
                location = f"{scope}/{section}/{name}"
                if "module" in step:
                    ref = step["module"]["ref"]
                    child = contained_file(path.parent, doc["modules"][ref]["path"])
                    context = f"failed validating subflow for '{name}': "
                    visit(child, prefix + context, f"{location}/module")
                elif "uses" in step:
                    action = step["uses"]
                    adapter = action.split(":")[0]
                    site = f"flow.{section}[{index}] '{name}' adapter '{adapter}'"
                    result[prefix + site] = Call(
                        location, action, policy(action, step.get("network"))
                    )

    visit(source, "", "root")
    return result


def blockers(graph: Calls) -> Calls:
    """Select unsupported process and MCP allowlists from expanded calls."""
    return {
        site: call
        for site, call in graph.items()
        if call.network["mode"] == "allowlist" and not call.action.startswith("http:")
    }


def ratchet(name: str, graph: Calls) -> None:
    """Reject changed destinations even on supported calls and clean fixtures."""
    if blockers(graph):
        raise ValueError(f"{name}: unsupported local allowlist")
    digest = hashlib.sha256(json.dumps(graph, sort_keys=True).encode()).hexdigest()
    actual = (sum(c.network["mode"] == "managed" for c in graph.values()), digest)
    if actual != KNOWN.get(name):
        raise ValueError(f"{name}: network baseline mismatch: {actual}")


def _run_explain(binary: Path, source: Path) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        home = base / "absent"
        run = subprocess.run(
            [
                binary,
                "workflows",
                "explain",
                "--path",
                source,
                "--home",
                home,
                "--format",
                "json",
            ],
            env=isolated_environment(base),
            cwd=base,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if home.exists() or home.is_symlink():
            raise ValueError("explain created its home")
        return run


def explain(binary: Path, source: Path, graph: Calls) -> dict | None:
    """Return a matching explanation or require the exact validation errors."""
    run = _run_explain(binary, source)
    expected = blockers(graph)
    if expected:
        lines = [
            "Error: command dispatch failed",
            "Caused by:",
            f"  {len(expected)} workflow validation error(s):",
            *(f"  {i}. {site}: {HINT}" for i, site in enumerate(expected, 1)),
        ]
        if (
            run.returncode != 1
            or run.stdout
            or run.stderr.rstrip().splitlines() != lines
        ):
            raise ValueError(f"{source.parent.name}: expected exact #117 diagnostics")
        return None
    if run.returncode or run.stderr:
        raise ValueError(f"{source.parent.name}: explain failed")
    report = json.loads(run.stdout)
    doc = load_yaml(source)
    actions = {}
    for path, step in report["steps"].items():
        if step["kind"] == "invoke":
            network = policy(
                step["action"], step["authority_requests"]["declared"]["step_network"]
            )
            for kind in ("declared", "bound"):
                authority = step["authority_requests"][kind]
                pairs = [
                    {"host": host, "port": 443}
                    for host in network.get("allow_hosts", [])
                    if network["mode"] == "managed"
                ]
                if (
                    authority["workflow_network"] is not None
                    or authority.get("managed_pairs", []) != pairs
                    or authority["status"] != "requested_not_authorized"
                    or network != policy(step["action"], authority["step_network"])
                ):
                    raise ValueError(f"{path}: unexpected tunnel authority")
            actions[path] = Call(path, step["action"], network)
    if (
        report["schema"] != "transist.workflow_explanation.v1"
        or report["workflow"] != {"id": doc["id"], "version": doc["version"]}
        or actions != {call.path: call for call in graph.values()}
    ):
        raise ValueError(f"{source.parent.name}: unexpected explanation")
    if doc["id"] == "edge_fault_advisory":
        steps = report["steps"]
        binding = {
            "$document": "diagnostic",
            "access": "read",
            "reviewed_by": "diagnostic_transfer",
        }
        if steps["root/steps/advise"]["bound_bindings"][
            "user_text_file"
        ] != binding or steps["root/steps/diagnostic_transfer"]["bound_bindings"][
            "review_documents"
        ] != [
            "diagnostic"
        ]:
            raise ValueError("Edge transfer must read the exact reviewed diagnostic")
    return report


def check_documents(binary: Path, probe: Path) -> None:
    """Explain a synthetic document read with only the adapter changed."""
    probe.write_text(DOCUMENT_PROBE.replace("ADAPTER", "process"))
    report = explain(binary, probe, calls(probe))
    binding = {"$document": "note", "access": "read"}
    if not report or report["steps"]["root/steps/send"]["documents"] != [
        {"path": "/path", "binding": binding}
    ]:
        raise ValueError("missing process document read")
    probe.write_text(DOCUMENT_PROBE.replace("ADAPTER", "http"))
    run = _run_explain(binary, probe)
    expected = (
        "Error: command dispatch failed\nCaused by:\n"
        "  $document bindings support process invoke actions only; "
        "HTTP/MCP are unsupported"
    )
    if run.returncode != 1 or run.stdout or run.stderr.rstrip() != expected:
        raise ValueError("expected HTTP document binding rejection")


def main() -> int:
    """Run offline controls and all catalog sources; return nonzero on drift."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transist", type=Path, required=True)
    parser.add_argument(
        "--strict", action="store_true", help="strict is now the default"
    )
    parser.add_argument(
        "--list", action="store_true", help="show network-enabled calls"
    )
    args = parser.parse_args()
    binary = args.transist.resolve(strict=True)
    check_version(binary)
    with tempfile.TemporaryDirectory() as directory:
        probe = Path(directory) / "workflow.yaml"
        for adapter in ("http", "process", "mcp"):
            probe.write_text(PROBE.replace("ADAPTER", adapter))
            explain(binary, probe, calls(probe))
        check_documents(binary, probe)
        print("Network and managed document controls passed")

    total = 0
    for folder, names in (
        ("examples", EXAMPLES),
        ("tests/fixtures/conversational_authoring", FIXTURES),
    ):
        for name in sorted(names):
            source = contained_file(ROOT, f"{folder}/{name}/workflow.yaml")
            graph = calls(source)
            if args.list:
                for site, call in graph.items():
                    if call.network["mode"] != "none":
                        print(name, site, call.action, call.network)
            ratchet(name, graph)
            explain(binary, source, graph)
            managed = sum(c.network["mode"] == "managed" for c in graph.values())
            total += managed
            print(f"{name}: {managed} managed / {len(graph)} invokes explained")
    print(f"Transist {VERSION}: {total} managed invokes; source checks only")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        sys.exit(f"Network check failed: {e}")
