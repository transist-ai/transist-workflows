# Device approval

Diagnose a failed simulated device and ask for approval before restarting its
`synchronization` service. This offline flow requires Transist v0.3.0,
Python 3.11 with SQLite, and `device@0.1.0` from the Transist Plugins catalog.
It needs no credentials.

Set `repo_path` to a disposable failed device workspace, as shown in
[the sample](inputs.example.yaml). The workflow needs full workspace access
for the restart; the diagnosis and verification actions are read-only.
Install the plugin and this workflow in a fresh standalone home.

The run waits at the `restart` gate without changing the device. Reject to
stop without a restart; approve to restart once and verify health. Use a fresh
fixture and run for each decision.
