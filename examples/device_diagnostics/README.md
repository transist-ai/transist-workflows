# Device diagnostics

Read simulated device health and diagnose only when it is unhealthy. This
offline flow requires Transist v0.3.0, Python 3.11 with SQLite, and
`device@0.1.0` from the Transist Plugins catalog. It needs no credentials.

Set `repo_path` to a disposable device workspace, as shown in
[the sample](inputs.example.yaml). The workspace is read-only. Install the
plugin and this workflow in a fresh standalone home, then run with either a
`healthy` or `failed` fixture created by the plugin's `demo.py`.

The healthy route skips `diagnose`; the failed route reports `service_failed`.
Both finish without changing the device.
