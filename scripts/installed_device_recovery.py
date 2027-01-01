"""Installed recovery and evidence scenarios for disposable Device fixtures."""

import json
import hashlib
from pathlib import Path
import subprocess

from check_examples import contained_file
from check_installed_examples import fixture_python, require
from installed_device import DeviceDriver

ROOT = Path(__file__).resolve().parents[1]


def restore_probe(driver: DeviceDriver, workspace: Path) -> None:
    """Restore only the probe through the selected plugin's real fixture helper."""
    helper = contained_file(driver.plugins, "plugins/device/demo.py")
    result = subprocess.run(
        [str(fixture_python()), "-B", str(helper), "restore-probe", str(workspace)],
        cwd=driver.workspace,
        env=driver.env,
        capture_output=True,
        timeout=driver.command_timeout,
    )
    require(result.returncode == 0, "device probe restore failed")


def report_bytes(driver: DeviceDriver, run: str) -> bytes:
    """Verify recorded report output and evidence metadata against retained bytes."""
    data = contained_file(
        driver.home,
        f"runs/run_{run}/artifacts/report/execution_001/"
        "evidence/000_device-report.json",
    ).read_bytes()
    result = driver.execution(run, "report", 1)["result"]
    entries = [
        item
        for item in result["evidence"]
        if Path(item["path"]).name == "000_device-report.json"
    ]
    require(
        len(entries) == 1
        and entries[0]["bytes"] == len(data)
        and entries[0]["sha256"] == hashlib.sha256(data).hexdigest(),
        "report bytes do not match recorded evidence metadata",
    )
    require(
        json.loads(data) == result["output"], "report does not match recorded output"
    )
    output = result["output"]
    keys = ("device_id", "service_state", "probe_available", "restart_count", "healthy")
    expected = (
        json.dumps({key: output[key] for key in keys}, indent=2) + "\n"
    ).encode()
    require(data == expected, "report bytes do not encode the recorded output")
    return data


def recovery(binary: Path, plugins: Path, base: Path) -> None:
    """Verify one synthetic approval, one restart and retry on the same run."""
    driver = DeviceDriver(binary, plugins, base, "device-recovery")
    try:
        reference = driver.install_example(
            ROOT / "examples/device_recovery/workflow.yaml"
        )
        workspace = driver.create_device("probe-down")
        state = driver.start(reference, "recovery", {"repo_path": str(workspace)})
        require(state["status"] == "blocked", "restart approval did not block")
        run_id = state["run_id"]
        require(
            driver.device_row(workspace) == ("device-001", "failed", 0, 0),
            "device changed before approval",
        )
        review = json.loads(driver.cli("runs", "gate", "review-id", "recovery").stdout)
        review_id = review["review_id"]
        require(isinstance(review_id, str) and bool(review_id), "missing review ID")
        driver.cli(
            "runs",
            "gate",
            "approve",
            "recovery",
            "restart",
            "--review-id",
            review_id,
            "--actor",
            "synthetic-fixture-reviewer",
            "--reason",
            "offline fixture decision",
        )
        state = driver.wait("recovery")
        require(
            state["run_id"] == run_id and state["status"] == "failed",
            "verification did not fail on the original run",
        )
        require(
            driver.device_row(workspace) == ("device-001", "running", 0, 1),
            "restart state is incorrect",
        )
        require(
            driver.execution("recovery", "verify_health", 1)["result"]["status"]
            == "failed",
            "first verification did not fail",
        )
        restore_probe(driver, workspace)
        driver.cli("runs", "retry", "recovery")
        state = driver.wait("recovery")
        require(
            state["run_id"] == run_id and state["status"] == "success",
            "retry did not complete the original run",
        )
        for step, count in (
            ("diagnose", 1),
            ("restart_service", 1),
            ("verify_health", 2),
            ("report", 1),
        ):
            require(
                state["steps"][step]["executions"] == count,
                f"unexpected execution count for {step}",
            )
            for number in range(1, count + 1):
                record = driver.execution("recovery", step, number)
                require(
                    record["run_id"] == run_id
                    and record["step_id"] == step
                    and record["execution"] == number,
                    "execution identity changed",
                )
        require(
            driver.execution("recovery", "verify_health", 2)["result"]["status"]
            == "success",
            "retry verification did not succeed",
        )
        restart = driver.execution("recovery", "restart_service", 1)["result"]
        require(
            restart["status"] == "success"
            and restart["output"] == {"changed": True, "restart_count": 1},
            "restart execution did not report one change",
        )
        require(
            driver.execution("recovery", "report", 1)["result"]["status"] == "success",
            "report execution failed",
        )
        require(
            driver.device_row(workspace) == ("device-001", "running", 1, 1),
            "retry changed restart count or failed to restore probe",
        )
        history = driver.home / "runs" / "run_recovery" / "gates" / "history"
        decisions = list(history.glob("restart-r*-*.json"))
        require(len(decisions) == 1, "expected exactly one gate decision")
        decision = json.loads(decisions[0].read_text())
        require(
            decision["review_id"] == review_id
            and decision["run_id"] == run_id
            and decision["gate_id"] == "restart"
            and decision["step_id"] == "approval"
            and decision["decision"] == "approved"
            and decision["actor"] == "synthetic-fixture-reviewer"
            and decision["reason"] == "offline fixture decision",
            "gate history does not match the synthetic review",
        )
        require(
            driver.execution("recovery", "approval", 1)["result"]["output"]["review_id"]
            == review_id,
            "gate wait does not match the reviewed visit",
        )
        report = json.loads(report_bytes(driver, "recovery"))
        require(
            report["healthy"] is True and report["restart_count"] == 1,
            "final report does not match recovered state",
        )
        print("PASS device_recovery: one decision, one restart, same-run retry")
    finally:
        driver.close()


def evidence(binary: Path, plugins: Path, base: Path) -> None:
    """Verify retained report bytes survive a later change to the fixture."""
    driver = DeviceDriver(binary, plugins, base, "device-evidence")
    try:
        reference = driver.install_example(
            ROOT / "examples/device_evidence/workflow.yaml"
        )
        workspace = driver.create_device("failed")
        before = (workspace / "device.sqlite3").read_bytes()
        state = driver.start(reference, "evidence", {"repo_path": str(workspace)})
        require(state["status"] == "success", "evidence run did not succeed")
        for step in ("diagnose", "report"):
            require(
                state["steps"][step]["executions"] == 1,
                f"expected one {step} execution",
            )
            record = driver.execution("evidence", step, 1)
            require(
                record["run_id"] == state["run_id"]
                and record["step_id"] == step
                and record["execution"] == 1
                and record["result"]["status"] == "success",
                f"invalid {step} execution",
            )
        require(
            driver.execution("evidence", "diagnose", 1)["result"]["output"]["fault"]
            == "service_failed",
            "wrong diagnostic",
        )
        saved = report_bytes(driver, "evidence")
        report = json.loads(saved)
        require(
            report["service_state"] == "failed"
            and report["healthy"] is False
            and report["restart_count"] == 0,
            "incorrect evidence content",
        )
        require(
            (workspace / "device.sqlite3").read_bytes() == before,
            "read-only run changed the fixture",
        )
        # Restart through the simulator library, not through the retained run.
        helper = contained_file(driver.plugins, "plugins/device/simulator.py")
        result = subprocess.run(
            [
                str(fixture_python()),
                "-B",
                "-c",
                "import sys; from pathlib import Path; "
                "sys.path.insert(0, sys.argv[1]); "
                "from simulator import restart_service; "
                "restart_service(Path(sys.argv[2]))",
                str(helper.parent),
                str(workspace),
            ],
            cwd=driver.workspace,
            env=driver.env,
            capture_output=True,
            timeout=driver.command_timeout,
        )
        require(result.returncode == 0, "fixture mutation failed")
        require(
            driver.device_row(workspace) == ("device-001", "running", 1, 1),
            "fixture mutation did not change device state",
        )
        require(report_bytes(driver, "evidence") == saved, "retained evidence changed")
        print("PASS device_evidence: retained report survives fixture mutation")
    finally:
        driver.close()
