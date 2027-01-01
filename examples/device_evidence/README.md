# Device evidence

Diagnose a failed simulated device and retain a JSON report. This offline flow
requires Transist v0.3.0, Python 3.11 with SQLite, and `device@0.1.0` from the
Transist Plugins catalog. It needs no credentials and uses read-only workspace
access.

Install the plugin and workflow in a fresh standalone home. Set `repo_path` to
an absolute path for a disposable `failed` device workspace, not the fictional
path in [the sample](inputs.example.yaml). The report records the device state
at the time of the report action.

After the run, open `transist --home "$H" runs show <run-id> --tui`. In the
viewer, select the report evidence `device-report.json` and press `o` to open
it. Replace `H` with the fresh home and `<run-id>` with the recorded run ID or
run reference. The run record and its execution-scoped evidence in the home's
run directory also retain the report. Later fixture changes should not change
the recorded report.

See [the explanation](explanation.txt) for the declared authority and steps.
