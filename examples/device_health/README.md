# Device health

Read the health of a simulated device with one local action. The workflow needs
Transist v0.3.0, Python 3.11 with SQLite support, and `device@0.1.0` from the
[Transist Plugins catalog](https://github.com/transist-ai/transist-plugins).
It needs no credentials, model, or network access.

The required `repo_path` input is the absolute path to the device workspace.
The [sample inputs](inputs.example.yaml) show its shape. The workflow needs
read-only access to that workspace and permission to invoke `device/health`.
See the [generated explanation](explanation.txt) for the action and its authority.
Use a fresh standalone home for this example.

Set `P` to the absolute plugin checkout path. Set `LAB` to an existing
disposable directory and `H` to a new runtime home outside the device workspace.
From this workflow checkout, run:

```sh
python3 "$P/plugins/device/demo.py" create "$LAB/healthy" healthy
transist --home "$H" home init --mode standalone
transist --home "$H" plugins install --path "$P/plugins/device/plugin.yaml"
transist --home "$H" workflows install --path examples/device_health/workflow.yaml
transist --home "$H" workflows run device_health@0.1.0 --input "repo_path=$LAB/healthy" --run-ref device-health --ui tui
```

In the run viewer, open the `health` step. A `healthy` fixture returns
`healthy: true`; a `failed` fixture returns `healthy: false`. Both runs succeed
and leave the SQLite database unchanged. For the failed case, create a new
workspace with the `failed` scenario and use a new run reference.
