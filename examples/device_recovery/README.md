# Device recovery

Diagnose a simulated device, approve a restart, and recover a failed
verification in the same run. This offline flow requires Transist v0.3.0,
Python 3.11 with SQLite, and `device@0.1.0` from the Transist Plugins catalog.
It needs no credentials.

Install the plugin and workflow in a fresh standalone home. Set `repo_path` to
an absolute path for a disposable `probe-down` device workspace, not the
fictional path in [the sample](inputs.example.yaml). The workflow needs full
workspace access for the restart; diagnosis, verification, and reporting use
read-only access.

The run waits at the `restart` gate. Approving restarts the simulated service.
Verification then fails because the probe is unavailable. Exit the viewer,
restore the probe with the plugin's `demo.py restore-probe` helper, and retry
the same run with `transist --home "$H" runs retry <run-id> --ui tui`.
Replace `H` with the fresh home and `<run-id>` with the recorded run ID or
run reference. The retry should verify health and produce a report without
another approval or restart. There are no automatic retries or failure cleanup.
Rejecting the gate stops the flow without a restart. Use a fresh fixture and
run for each attempt.

See [the explanation](explanation.txt) for the declared authority and steps.
