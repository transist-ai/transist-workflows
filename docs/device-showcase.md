# Device showcase

Explore five independent workflows against a simulated device. After setup, they
need no network, hardware, Docker, credentials or model calls. The restart changes
only a SQLite database in the disposable workspace. See [validation](validation.md)
for recorded checks.

## Before you start

- Use `transist` and `transist-admin` v0.3.0 and Python 3.11 with SQLite. See
  [compatibility](compatibility.md) for the runtime commit and platform limits.
- Use a checkout of this repository and a fresh sibling `transist-plugins`
  checkout at `16ad782e9cfc5f198b7e0376b8d91704e623bf4b`, the same
  `PLUGINS_REV` used in [CI](../.github/workflows/validate.yml).
- On repeat, use a fresh workspace path and a new run reference. The setup helper
  refuses existing workspace directories.

From the workflow checkout root, clone the public plugin catalog into a new
sibling directory and verify its exact revision. This checkout requires network
access. Do not replace an existing checkout or discard local changes.

```sh
W="$(pwd -P)"
git clone https://github.com/transist-ai/transist-plugins.git "$W/../transist-plugins" &&
git -C "$W/../transist-plugins" checkout --detach 16ad782e9cfc5f198b7e0376b8d91704e623bf4b &&
test "$(git -C "$W/../transist-plugins" rev-parse HEAD)" = 16ad782e9cfc5f198b7e0376b8d91704e623bf4b &&
test -z "$(git -C "$W/../transist-plugins" status --porcelain)"
```

Stop if any command fails. Then create a fresh lab and a separate home. This
uses the ignored `tmp` directory in the workflow checkout. Do not use an
operational home or real inputs.

```sh
W="$(pwd -P)"
P="$(cd "$W/../transist-plugins" && pwd -P)"
mkdir -p "$W/tmp"
SESSION="$(mktemp -d "$W/tmp/device-showcase.XXXXXX")"
SESSION="$(cd "$SESSION" && pwd -P)"
mkdir "$SESSION/lab"
LAB="$(cd "$SESSION/lab" && pwd -P)"
H="$SESSION/home"
transist --version
transist-admin --version
python3 --version
python3 -c 'import sqlite3; print(sqlite3.sqlite_version)'
transist --home "$H" home init --mode standalone
transist --home "$H" plugins install --path "$P/plugins/device/plugin.yaml"
```

The plugin install applies without a confirmation prompt. Review its manifest
and effects before running it. Each new workflow installation below shows a plan
and asks for confirmation in an interactive terminal. Without an interactive
terminal it prints the plan and exits without installing; `--approve` applies a
valid plan without a prompt. Review workflow access before accepting. The commands
use the selected v0.3.0 executables on `PATH`; verify them before starting. The
helper is source-only, not part of the installed plugin.

## Health

[Workflow details](../examples/device_health/README.md). A healthy fixture
returns `healthy: true` and `restart_count: 0`; no state changes.

```sh
python3 "$P/plugins/device/demo.py" create "$LAB/health" healthy
transist --home "$H" workflows install --path "$W/examples/device_health/workflow.yaml"
transist --home "$H" workflows run device_health@0.1.0 --input "repo_path=$LAB/health" --run-ref health --ui tui
transist --home "$H" runs show health
```

Inspect the `health` step in the viewer or the saved run record.

## Diagnostics

[Workflow details](../examples/device_diagnostics/README.md). A failed fixture
routes through `diagnose`, which reports `service_failed`; it does not restart.

```sh
python3 "$P/plugins/device/demo.py" create "$LAB/diagnostics" failed
transist --home "$H" workflows install --path "$W/examples/device_diagnostics/workflow.yaml"
transist --home "$H" workflows run device_diagnostics@0.1.0 --input "repo_path=$LAB/diagnostics" --run-ref diagnostics --ui tui
transist --home "$H" runs show diagnostics
```

Inspect the `health`, `diagnose` and `finish` steps. A separate healthy fixture
skips `diagnose`.

## Approval

[Workflow details](../examples/device_approval/README.md). The run waits at the
`restart` gate with zero restarts. Approve in the viewer to restart once and
verify health. Reject instead to stop without a restart; use a fresh fixture and
run reference to try the other decision.

```sh
python3 "$P/plugins/device/demo.py" create "$LAB/approval" failed
transist --home "$H" workflows install --path "$W/examples/device_approval/workflow.yaml"
transist --home "$H" workflows run device_approval@0.1.0 --input "repo_path=$LAB/approval" --run-ref approval --ui tui
transist --home "$H" runs show approval
```

Inspect the gate decision, `restart_service` and `verify_health` in the run.
Only approve a run whose effects you intend.

## Recovery

[Workflow details](../examples/device_recovery/README.md). Approve the restart;
verification fails because the probe is unavailable. Exit the viewer, restore
the probe and retry the same run. The retry should succeed without another
approval or restart.

```sh
python3 "$P/plugins/device/demo.py" create "$LAB/recovery" probe-down
transist --home "$H" workflows install --path "$W/examples/device_recovery/workflow.yaml"
transist --home "$H" workflows run device_recovery@0.1.0 --input "repo_path=$LAB/recovery" --run-ref recovery --ui tui
# Approve, wait for verify_health to fail, then exit the viewer.
python3 "$P/plugins/device/demo.py" restore-probe "$LAB/recovery"
transist --home "$H" runs retry recovery --ui tui
transist --home "$H" runs show recovery
```

Inspect the same run ID, the single gate decision and restart, both verification
attempts and the final report. There is no automatic retry or failure cleanup.

## Evidence

[Workflow details](../examples/device_evidence/README.md). This run diagnoses
the failed fixture and retains a report without changing the workspace.

```sh
python3 "$P/plugins/device/demo.py" create "$LAB/evidence" failed
transist --home "$H" workflows install --path "$W/examples/device_evidence/workflow.yaml"
transist --home "$H" workflows run device_evidence@0.1.0 --input "repo_path=$LAB/evidence" --run-ref evidence --ui tui
transist --home "$H" runs show evidence
transist --home "$H" runs show evidence --tui
```

In the viewer select the report evidence `device-report.json` and press `o`.
The run record identifies the execution; its retained evidence is in the
home's run directory under `artifacts/report/execution_001/evidence/` as
`000_device-report.json`. Later fixture changes do not update that report.
