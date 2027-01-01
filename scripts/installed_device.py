"""Installed checks against the real Device plugin and disposable SQLite state."""

import json
from pathlib import Path
import subprocess

from check_examples import ROOT, contained_file
from check_installed_examples import fixture_python, require
from installed_delivery import DeliveryDriver


class DeviceDriver(DeliveryDriver):
    """Use the original example and limit device fixture waits."""

    command_timeout = 30
    settlement_timeout = 30

    def install_example(self, workflow: Path) -> str:
        """Check the resolved snapshot and install the exact authored flow."""
        self.install_plugins(workflow)
        report = self.explanation(workflow)
        require(
            report["pins"]["device@0.1.0"]["status"] == "resolved",
            "device@0.1.0 did not resolve",
        )
        self.cli("workflows", "check", "--path", str(workflow))
        self.cli("workflows", "install", "--path", str(workflow), "--approve")
        return f"{report['workflow']['id']}@{report['workflow']['version']}"

    def create_device(self, scenario: str) -> Path:
        """Create a fresh workspace using the selected plugin checkout's helper."""
        setup = contained_file(self.plugins, "plugins/device/demo.py")
        workspace = self.workspace / scenario
        result = subprocess.run(
            [
                str(fixture_python()),
                "-B",
                str(setup),
                "create",
                str(workspace),
                scenario,
            ],
            cwd=self.workspace,
            env=self.env,
            capture_output=True,
            timeout=self.command_timeout,
        )
        (self.root / f"{scenario}-setup.stdout").write_bytes(result.stdout)
        (self.root / f"{scenario}-setup.stderr").write_bytes(result.stderr)
        require(result.returncode == 0, f"device setup failed for {scenario}")
        return workspace

    def execution(self, run: str, step: str, number: int) -> dict:
        """Read the immutable record for one execution of a device step."""
        path = contained_file(
            self.home,
            f"runs/run_{run}/step_executions/{step}/execution_{number:03}.json",
        )
        return json.loads(path.read_text(encoding="utf-8"))


def health(binary: Path, plugins: Path, base: Path) -> None:
    """Require both health results to succeed without changing the fixtures."""
    workflow = ROOT / "examples/device_health/workflow.yaml"
    driver = DeviceDriver(binary, plugins, base, "device-health")
    try:
        reference = driver.install_example(workflow)
        for scenario, service_state, healthy in (
            ("healthy", "running", True),
            ("failed", "failed", False),
        ):
            workspace = driver.create_device(scenario)
            before = contained_file(workspace, "device.sqlite3").read_bytes()
            state = driver.start(reference, scenario, {"repo_path": str(workspace)})
            require(state["status"] == "success", f"{scenario} run did not succeed")
            require(set(state["steps"]) == {"health"}, "unexpected device health steps")
            step = state["steps"]["health"]
            require(
                step["status"] == "succeeded" and step["executions"] == 1,
                "expected one successful health execution",
            )
            execution = driver.execution(scenario, "health", 1)
            result = execution["result"]
            require(
                execution["run_id"] == state["run_id"]
                and execution["step_id"] == "health"
                and execution["execution"] == 1
                and result["status"] == "success"
                and result == step["last_result"],
                "health execution record does not match the run state",
            )
            output = result["output"]
            require(
                output
                == {
                    "device_id": "device-001",
                    "service_state": service_state,
                    "probe_available": True,
                    "restart_count": 0,
                    "healthy": healthy,
                }
                and output["healthy"] is healthy
                and output["probe_available"] is True
                and type(output["restart_count"]) is int,
                f"unexpected health result for {scenario}",
            )
            require(
                {path.name for path in workspace.iterdir()} == {"device.sqlite3"}
                and contained_file(workspace, "device.sqlite3").read_bytes() == before,
                f"{scenario} workspace changed",
            )
            print(
                f"PASS {scenario}: healthy={str(healthy).lower()}; database unchanged"
            )
    finally:
        driver.close()
