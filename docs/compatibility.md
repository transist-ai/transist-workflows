# Public compatibility baseline

Use `transist` and `transist-admin` from [v0.3.0](https://github.com/transist-ai/transist/releases/tag/v0.3.0).
Both must report `0.3.0`. CI builds the release commit and checks out the
plugin catalog by its full commit ID:

| Component | Exact commit |
| --- | --- |
| [Runtime and admin](https://github.com/transist-ai/transist/commit/7e6ee5322efc0b383254d3408c98c4bda722d102) | `7e6ee5322efc0b383254d3408c98c4bda722d102` |
| [Plugin catalog](https://github.com/transist-ai/transist-plugins/commit/16ad782e9cfc5f198b7e0376b8d91704e623bf4b) | `16ad782e9cfc5f198b7e0376b8d91704e623bf4b` |

CI and the [showcase guide](device-showcase.md) use this same plugin revision.
See [validation](validation.md) for recorded checks.

Managed connections now have a default limit of 32 per attempt. A blocked
optional request no longer overrides a successful plugin result.

### Historical compatibility evidence

The earlier #128 macOS check used 12 exact plugin payloads, including the
final Jira attachment change, across all four examples and three authoring
fixtures. Independent reinstalls of those bytes passed all 12 authored demos.
The `installed-inventories.json` SHA-256 is
`8d6eee9feb175364b738b32fdc77e7c168ad264269d2b09597845e4195c15a61`.
It hashes compact, sorted JSON mapping each `*-payload.json` filename to
its file digests. The check shared a single macOS Ollama build. Independent
rebuilds can differ in Mach-O UUID, build ID or ad-hoc signature.

**Runtime #117:** The original `v0.2.0` release predates the rejection of
process and MCP destination allowlists. Builds with #117 block Edge fault
advisory, Agent plugin canary, Cursor ticket delivery and Hotfix ticket
delivery at their previous revisions. Neither older build supports these
managed sources. See the [offline checks](validation.md#managed-network-checks).

| Component | Role | Exact commit |
| --- | --- | --- |
| [Runtime candidate](https://github.com/transist-ai/transist/commit/c38db26a72b3451e7069c86752ad2e7028fe7d72) | Historical publication evidence | `c38db26a72b3451e7069c86752ad2e7028fe7d72` |
| [Verified runtime release](https://github.com/transist-ai/transist/releases/tag/v0.2.0) | `v0.2.0` | `a7c0d1dcba272868eee38be1b116c2456b76826b` |
| [Runtime #117](https://github.com/transist-ai/transist/commit/01e3c0795d5e8d80b95d9fde9ce7a54d82cb5395) | Network regression check | `01e3c0795d5e8d80b95d9fde9ce7a54d82cb5395` |
| [Previous plugin catalog](https://github.com/transist-ai/transist-plugins/commit/7fc126b42dc6c0cdeb6b137c72b120395a5a4129) | Historical snapshots | `7fc126b42dc6c0cdeb6b137c72b120395a5a4129` |

The verified `transist-v0.2.0-aarch64-apple-darwin.tar.gz` archive has SHA-256
`68e34613f4da4e58c1c371db5473ac2a00d96b5ac7b2d51c68f86352f373b2e7`.
Its CLI reproduced the earlier Cursor `0.1.8` and Hotfix `0.2.4` reports
twice with six pinned plugins each. Historical projection SHA-256 values:

- Cursor `0.1.8`: `8407c1b7556bb2cf50f564a3ef93cd81b23cd5fe9b1e5929a9f90dbeea4ae0f7`
- Hotfix `0.2.4`: `cea8cf2396cea3b7bac40395912767681b61440d64451ac9778eb7400c4d82b5`

The earlier Edge `0.1.1` and Canary `0.2.3` projections also predate
managed networking. These checks did not run workflows.

### Version and package boundaries

The initial maintained workflow/module releases and exact plugin pins are `0.1.0`.
After publication, each workflow and module may advance independently using SemVer
(`MAJOR.MINOR.PATCH`, optionally with prerelease and build metadata). Plugin pins
must be exact SemVer identities, including any prerelease or build metadata, not
ranges, wildcards or floating tags. Schemas remain `transist.flow.v1` and
`transist.module.v1`. Published versioned payloads are immutable: changed bytes
require a new version, a newly reviewed package and, for signed packages, a new
signature. Never overwrite an installed payload; use a fresh home and preserve the
preceding bundle and home for recovery. This repository distributes unsigned
authored source, not signed bundles. See [scripts/README.md](../scripts/README.md)
for validation.

Start new runs in fresh homes with reviewed packages. Keep each previous
runtime binary, home and bundle together for unfinished runs and rollback.
Rollback does not undo external effects.

The following pins describe the current checked-in examples, not future releases:

| Example | Exact plugin pins |
| --- | --- |
| `edge_fault_advisory@0.2.1` | `shell` at `0.1.0`; `openai.compatible` at `0.2.1` |
| `ai_agent_plugins_canary@0.3.4` | `anthropic`, `openai.compatible`, `opencode.cli` at `0.2.1`; `cursor.cli` at `0.1.1`; `freehand.cli`, `ollama.cli` at `0.1.2`; `github.copilot.cli` at `0.1.0` |
| `cursor_ticket_delivery@0.3.0` | `git.cli` at `0.2.1`; `jira.rest` at `0.2.0`; `cursor.cli` and `openspec` at `0.1.1`; `github.cli`, `shell` at `0.1.0` |
| `hotfix_ticket_delivery@0.3.1` | `git.cli` at `0.2.1`; `freehand.cli` at `0.1.2`; `jira.rest` at `0.2.0`; `github.cli`, `github.copilot.cli`, `shell` at `0.1.0` |
| Five `device_*@0.1.0` examples | `device` at `0.1.0` |

### Managed dispatch platforms

[Managed network policy](https://github.com/transist-ai/transist/blob/v0.3.0/docs/public/reference/network-policy.md#host-and-client-requirements)
supports only:

- **Apple Silicon macOS** with `sandbox-exec`.
- **Linux x86-64** with GNU libc or Alpine musl, a matching
  `transist-sandbox-launcher` and Bubblewrap able to create private user,
  network and PID namespaces.

**Linux ARM64 is unsupported for managed dispatch.** The historical macOS
ARM64 and Linux ARM64 fixture gate predates this mode. Unsupported hosts
fail closed. The [hosted GNU job](https://github.com/transist-ai/transist/actions/runs/52285818627/job/161699252170)
at `70aafeb` failed because Bubblewrap could not mount `/proc`. The follow-up
`cc127a6` changes CI only. See [#128 checks](https://github.com/transist-ai/transist/pull/128/checks)
for the historical follow-up.

### Client prerequisites

**Earlier Cursor compatibility check:** Cursor Agent
`2026.12.10-878bda3` sent `CONNECT api2.cursor.sh:443 HTTP/1.1` with correct
preemptive Basic authentication but `Host: api2.cursor.sh` without `:443`.
Runtime #128 rejected it in isolated macOS probes with `NODE_USE_ENV_PROXY`
set to both `0` and `1`. Require a compliant client that includes the port.
The earlier OpenCode CLI probe did not reach a verified tunnel. The canary
now uses the embedded SDK with tools denied. See the [canary setup](../examples/ai_agent_plugins_canary/README.md).

The pinned native model and Jira clients use the managed connector.
External CLIs and descendants must honor the fresh `HTTPS_PROXY`/`https_proxy`
environment, send HTTP/1.1 CONNECT with matching Host and preemptive Basic
authentication, wait for 200, then send matching visible TLS SNI and verify
certificates. Never put proxy credentials in arguments, config or logs.
No SSH, direct fallback, QUIC or extra hosts. The broker cannot inspect
encrypted paths or content. Cross-host Jira attachment downloads, login
flows and CLI updates may fail. A synthetic macOS probe of Freehand 0.1.3
OpenAI Responses observed CONNECT, Host, Basic and SNI when both proxy
variables reached the child. No live CLI or provider support is claimed.

Use named Git remotes with GitHub HTTPS fetch and push URLs on 443, no
embedded credentials or SSH rewrites. The shell helpers and `git.cli@0.2.1`
set `GIT_HTTP_PROXY_AUTHMETHOD=basic` for managed Git. Local rejecting-peer
probes covered Git 2.53.0 with that setting and `gh api` 2.86.0 only.
Keep checkout hooks, LFS, commit hooks and project verification offline;
preload objects and dependencies. Cursor OpenSpec uses the Cursor backend.
Governed installation requires signed packages.

The canary's `openai.compatible` defaults to `https://openrouter.ai/api/v1`
and also allows `https://api.openai.com/v1`. Set `OPENAI_COMPATIBLE_API_KEY`
for the selected provider; other hosts require a reviewed network allowlist
change. Historical five-provider receipts do not validate this revision.

Workflow YAML is authoritative. Source checks install selected contracts in fresh
disposable homes and may build the Ollama adapter using a real Go toolchain.
They dispatch no workflow. The fast Ubuntu CI job runs the separate static
checker. The macOS ARM64 PR job tests Cursor verification routing, one
installed retry and the five Device examples; the full export suite is manual.
See [validation](validation.md) for recorded checks.

Installed checks require isolated Python 3.11, real Go and the
platform prerequisites above. Linux namespace fixtures
need a dedicated privileged controller and root-owned source copies. macOS fixture
paths must be canonical and sandbox-visible, outside protected system temp roots.
No sandbox policy changes are part of validation.

The recorded publication scope used native macOS source validation and five
synthetic hotfix runtime regressions with the historical candidates above. Those
results and earlier Linux results are historical evidence, not validation of the
seven-provider target, final-release-byte acceptance or later versioned payloads.
Do not relabel historical results as evidence for a new release; validate the exact
new workflow, module, plugin and runtime tuple separately.

See [validation](validation.md) for current acceptance status and the complete
command inventory. [Archived evidence](history/compatibility-before-publication.md)
describes older development tuples only. Deterministic fake-provider tests do not
establish live account readiness, operational permission or governed trust.
