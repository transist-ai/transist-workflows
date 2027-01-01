"""Installed checks against the real Device plugin and disposable SQLite state."""

import json
from pathlib import Path
import sqlite3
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

    def create_device(self, scenario: str, *, name: str | None = None) -> Path:
        """Create a fresh workspace using the selected plugin checkout's helper."""
        setup = contained_file(self.plugins, "plugins/device/demo.py")
        workspace = self.workspace / (name or scenario)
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

    def device_row(self, workspace: Path) -> tuple:
        """Read the real simulator row without opening the database for writing."""
        database = contained_file(workspace, "device.sqlite3")
        connection = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
        try:
            rows = connection.execute(
                "SELECT device_id, service_state, probe_available, restart_count "
                "FROM device"
            ).fetchall()
            require(len(rows) == 1, "expected exactly one simulated device")
            return rows[0]
        finally:
            connection.close()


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


def diagnostics(binary: Path, plugins: Path, base: Path) -> None:
    """Run both diagnostic branches using real installed actions."""
    driver = DeviceDriver(binary, plugins, base, "device-diagnostics")
    try:
        reference = driver.install_example(
            ROOT / "examples/device_diagnostics/workflow.yaml"
        )
        for scenario in ("healthy", "failed"):
            workspace = driver.create_device(scenario)
            before = (workspace / "device.sqlite3").read_bytes()
            state = driver.start(reference, scenario, {"repo_path": str(workspace)})
            require(state["status"] == "success", f"{scenario} run failed")
            health_record = driver.execution(scenario, "health", 1)
            require(
                health_record["run_id"] == state["run_id"]
                and health_record["result"] == state["steps"]["health"]["last_result"]
                and health_record["result"]["output"]["healthy"]
                is (scenario == "healthy"),
                "unexpected health output",
            )
            step = state["steps"]["diagnose"]
            if scenario == "healthy":
                require(
                    step["status"] == "skipped" and step["executions"] == 0,
                    "healthy run diagnosed the device",
                )
            else:
                require(step["executions"] == 1, "failed run did not diagnose")
                record = driver.execution(scenario, "diagnose", 1)
                require(
                    record["result"]["status"] == "success"
                    and record["result"] == step["last_result"]
                    and record["result"]["output"]["fault"] == "service_failed",
                    "wrong diagnostic result",
                )
            require(
                state["steps"]["finish"]["status"] == "succeeded",
                "diagnostic route did not finish",
            )
            require(
                (workspace / "device.sqlite3").read_bytes() == before, "device changed"
            )
            require(
                driver.device_row(workspace)
                == (
                    "device-001",
                    "running" if scenario == "healthy" else "failed",
                    1,
                    0,
                ),
                "unexpected device row",
            )
    finally:
        driver.close()


def approval(binary: Path, plugins: Path, base: Path) -> None:
    """Exercise reject and approve as separate synthetic review visits."""
    driver = DeviceDriver(binary, plugins, base, "device-approval")
    try:
        reference = driver.install_example(
            ROOT / "examples/device_approval/workflow.yaml"
        )
        for decision in ("reject", "approve"):
            workspace = driver.create_device("failed", name=decision)
            before = (workspace / "device.sqlite3").read_bytes()
            state = driver.start(reference, decision, {"repo_path": str(workspace)})
            require(state["status"] == "blocked", "approval gate did not block")
            require(
                state["steps"]["approval"]["status"] == "blocked"
                and driver.device_row(workspace) == ("device-001", "failed", 1, 0),
                "gate did not block before restart",
            )
            require(
                (workspace / "device.sqlite3").read_bytes() == before, "early restart"
            )
            diagnose = driver.execution(decision, "diagnose", 1)
            require(
                diagnose["result"]["output"]["fault"] == "service_failed",
                "wrong diagnostic before approval",
            )
            review = json.loads(
                driver.cli("runs", "gate", "review-id", decision).stdout
            )
            review_id = review["review_id"]
            require(isinstance(review_id, str) and bool(review_id), "missing review ID")
            driver.cli(
                "runs",
                "gate",
                decision,
                decision,
                "restart",
                "--review-id",
                review_id,
                "--actor",
                "synthetic-fixture-reviewer",
                "--reason",
                "offline fixture decision",
            )
            state = driver.wait(decision)
            if decision == "reject":
                require(state["status"] == "failed", "rejection did not fail the run")
                require(
                    state["steps"]["approval"]["status"] == "failed"
                    and state["steps"]["approval"]["last_result"]["output"]["decision"]
                    == "rejected"
                    and driver.device_row(workspace) == ("device-001", "failed", 1, 0),
                    "rejection gate or device row is wrong",
                )
                require(
                    (workspace / "device.sqlite3").read_bytes() == before,
                    "rejection changed device",
                )
                require(
                    state["steps"]["restart_service"]["executions"] == 0,
                    "restart after rejection",
                )
            else:
                require(state["status"] == "success", "approved run failed")
                require(
                    state["steps"]["approval"]["last_result"]["output"]["decision"]
                    == "approved"
                    and state["steps"]["restart_service"]["executions"] == 1
                    and state["steps"]["verify_health"]["executions"] == 1
                    and driver.device_row(workspace) == ("device-001", "running", 1, 1),
                    "approval or final device state is wrong",
                )
                restart = driver.execution(decision, "restart_service", 1)["result"]
                verify = driver.execution(decision, "verify_health", 1)["result"]
                require(
                    restart["status"] == "success"
                    and restart == state["steps"]["restart_service"]["last_result"]
                    and restart["output"]["changed"] is True
                    and restart["output"]["restart_count"] == 1,
                    "restart did not change the device exactly once",
                )
                require(
                    verify["status"] == "success"
                    and verify == state["steps"]["verify_health"]["last_result"]
                    and verify["output"]["healthy"] is True,
                    "verification did not report health",
                )
    finally:
        driver.close()
