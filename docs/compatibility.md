# Public compatibility baseline

Use the published **Transist 0.1.1** runtime and matching admin binary, and exact
plugin releases matching each workflow's pins. Verify downloaded archives with the
release's checksums and Minisign procedure before selecting explicit executables.
Version output alone is not provenance.

| Component | Release | Exact commit |
| --- | --- | --- |
| [Runtime](https://github.com/transist-ai/transist/releases/tag/v0.1.1) | `v0.1.1` | `da0d54b02eadb1cae323bd8fdf27864c73a43a3c` |
| [Plugins](https://github.com/transist-ai/transist-plugins/releases/tag/v0.1.0) | `v0.1.0` | `3744f23b2a6f9e87a8847944a1d614668db423e0` |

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

Runtime 0.1.1 fixes bounded-loop successor routing for newly compiled recipes.
Compile new recipes and start new runs in fresh homes to adopt it. Previously
prepared recipes without routing metadata keep legacy behavior on resume/replay;
never retrofit persisted recipes or strip routing metadata. Preserve each preceding
runtime/home pair and reviewed bundle for recovery. Rollback returns to that
matching pair and does not undo external effects.

The following pins describe the current checked-in examples, not future releases:

| Example | Exact plugin pins |
| --- | --- |
| `edge_fault_advisory` | `shell`, `openai.compatible` at `0.1.0` |
| `ai_agent_plugins_canary` | `anthropic`, `openai.compatible` at `0.1.1`; `ollama.cli` at `0.1.2`; `cursor.cli`, `freehand.cli`, `github.copilot.cli`, `opencode.cli` at `0.1.0` |
| `cursor_ticket_delivery` | `git.cli` at `0.2.0`; `cursor.cli`, `github.cli`, `jira.rest`, `openspec`, `shell` at `0.1.0` |
| `hotfix_ticket_delivery` | `git.cli` at `0.2.0`; `freehand.cli`, `github.cli`, `github.copilot.cli`, `jira.rest`, `shell` at `0.1.0` |

The `0.1.0` plugin release above does not provide `git.cli@0.2.0`. Delivery
validation requires the separately updated exact package and new evidence; the
historical plugin-release receipt does not establish its availability.

The canary's `openai.compatible` defaults to `https://openrouter.ai/api/v1`
and also allows `https://api.openai.com/v1`. Set `OPENAI_COMPATIBLE_API_KEY`
for the selected provider; other hosts require a reviewed network allowlist
change. Historical five-provider receipts do not validate this revision.

Workflow YAML is authoritative. Source checks install selected contracts in fresh
disposable homes and may build the Ollama adapter using a real Go toolchain.
They dispatch no workflow. The fast Ubuntu CI job runs the separate static
checker. The macOS ARM64 PR job tests Cursor verification routing and one
installed retry; the full export suite is manual. See [validation](validation.md).

Full installed acceptance (deferred for this experimental release) requires
native macOS ARM64 and Linux ARM64, isolated Python
3.11, real Go, and the platform sandbox prerequisites. Linux namespace fixtures
need a dedicated privileged controller and root-owned source copies. macOS fixture
paths must be canonical and sandbox-visible, outside protected system temp roots.
No sandbox policy changes are part of validation.

The recorded publication scope used native macOS source validation and five
synthetic hotfix runtime regressions with these exact public dependencies. Those
results and earlier Linux results are historical evidence, not validation of the
seven-provider target, final-release-byte acceptance or later versioned payloads.
Do not relabel historical results as evidence for a new release; validate the exact
new workflow, module, plugin and runtime tuple separately.

See [validation](validation.md) for current acceptance status and the complete
command inventory. [Archived evidence](history/compatibility-before-publication.md)
describes older development tuples only. Deterministic fake-provider tests do not
establish live account readiness, operational permission or governed trust.
