# Validation

## Acceptance status

### Managed network checks

Use the [v0.3.0 runtime and pinned plugins](compatibility.md). The macOS job
builds the release commit, checks explanations and verifies the plugin checkout
and peer helper digest.

On Apple Silicon macOS, the v0.3.0 release CLI passed the offline network
gate for all seven sources. All four examples passed unbound and bound
checks, including both Hotfix planning branches. Two explanations per example
with installed plugins reproduced all four checked-in projections. The three
authoring fixtures passed source checks, repeated explanations and the expected
two-approval revision comparison. These checks did not dispatch workflows.
Full installed acceptance on both platforms remains pending.

From the repository root, with `requirements-dev.txt` installed:

```sh
mkdir -p tmp
python3 -B scripts/check_network.py --transist /absolute/path/to/transist --list
python3 -B scripts/check_examples.py --fixture-policy --transist /absolute/path/to/transist \
  --plugins-dir /absolute/path/to/transist-plugins --home-base "$PWD/tmp"
```

The network gate checks `--version` and runs `workflows explain --path ... --home ... --format json`.
Each call gets a fresh, absent home. No plugin install, probe of a live service,
authorization or dispatch occurs. The synthetic HTTP allowlist must explain.
Process and MCP allowlists must return `network_allowlist_unsupported`.
With `mode: none`, a synthetic managed document read must explain for process
and fail for HTTP with the process-only binding error.
The three authoring fixtures must explain with their `none` and `loopback`
modes. Missing installed pins remain unresolved.

| Source | Previous #117 blockers | Managed now | None | Loopback |
| --- | ---: | ---: | ---: | ---: |
| Edge | 1 | 1 | 1 | 0 |
| Canary | 6 | 6 | 0 | 1 |
| Cursor | 43 | 35 | 60 | 0 |
| Hotfix | 30 | 25 | 28 | 0 |

These are expanded invokes across branches, repeated modules and cleanup.
Static CI pins every path, action and policy, including offline calls.
Strict checking is the default. The CLI gate compares declared and bound
`managed_pairs`, status and action paths, and checks Edge's reviewed document
binding. Explanation requests authority but grants none. The earlier published
`v0.2.0` checks predate #117's process/MCP allowlist rejection.

The second command stages exact plugins and checks unbound and sample-bound
source without secrets or dispatch. `--fixture-policy` permits grants only in
fresh disposable allowlist homes. The checker requires a missing-capability
failure first, then matches the complete suggestion against `FIXTURE_POLICIES`
after normalizing only the synthetic workspace and Cursor paths. Review all
grants before updating a digest. Hotfix checks both `enable_planning: false`
and `true` from empty grants. Planning adds only `freehand.cli@0.1.2/exec_task`,
`FREEHAND_API_KEY` read, workspace list/read and `https://api.openai.com:443`
tunnel authority. For real inputs follow
[governed use](governed-use.md) for authorization and live preflight.

### Historical local #128 macOS checks

The snapshot recorder and original local checks used
`70aafebcec0d6b7a1c01d666df9570710cb659f4`, before the CI-only follow-up.

Managed Jira issue and attachment retrieval passed with the final Jira
payload. This macOS test used a disposable, offline-only #128 CLI that
redirected DNS resolution and dialing to a local synthetic TLS peer while
retaining the actual sandbox and broker. Separate bound checks passed both
Hotfix planning branches. See the [joint inventory](compatibility.md) for
the exact reinstalled payloads. These results do not establish live provider
or external CLI compatibility.

The four original sources passed unbound checks and five bound configurations.
For each workflow the recorder installed every selected plugin, compared staged
and installed bytes, verified resolved pins and compared two raw explanations.
Projection SHA-256 values:

| Workflow | Projection SHA-256 |
| --- | --- |
| Edge `0.2.0` | `fedecba4413575544d5e290c6a28803bdaf0f2a4abe724a9567dd9b240d99170` |
| Canary `0.3.0` | `b762d38de14111f6f0e80ca84137f71fb811cc2fdf965df900515ffdcefc91f9` |
| Cursor `0.3.0` | `7b15ab31f2f3856d47ee0c163136697292e849e5099b0911044ba7f45b058dcd` |
| Hotfix `0.3.0` | `b90428a0b094c2aa5a5936abcf24d9d824fb4f2dc3e1555d83a6bd39dfa1efc6` |

Use the following command for isolated unsigned acceptance. It checks the
original explanations, then runs disposable copies with local peers. It
does not validate managed transport, governed signing or live credentials.

```sh
python3 -B scripts/check_installed_examples.py --standalone-only \
  --transist "$TRANSIST_BIN" --admin-bin "$ADMIN_BIN" \
  --plugins-dir "$PLUGINS_DIR" --fixture-base "$FIXTURE_BASE"
```

### Previous Cursor PR gate (`0.1.4`)

Run static checks, verification-routing
units and one installed `verification-retry-after-approval` scenario. It must
preserve the approved candidate and document revisions, perform one implementation
review, and spend no remediation attempt before successful verification and commit.
The larger suite below is a manual full acceptance check. Remediation change inventories
and extra review summaries from the earlier 0.1.5 experiment are deferred.

The historical unfiltered 0.1.5 run did not pass: Darwin teardown could not
certify process ancestry. The focused 0.1.4 installed retry passed locally with
confirmed teardown. This is evidence for the retry contract only.

The optional `comment_marker` delivery revisions pin `git.cli@0.2.0`. On macOS
ARM64, verified runtime 0.1.1 and the updated local plugin checkout passed all
four unbound and representative-bound source checks. Both delivery explanation
snapshots were regenerated from two identical CLI reports per workflow.

Separate installed runs passed all nine Cursor and six hotfix scenarios with
zero skips. Each changes scenario verifies that the custom marker reaches both
the implementation and PR-review scanners: located custom-marker comments reach
the fake model, while default-marker decoys do not. Other scenarios omit the
optional input. Cursor exercises Jira-fetch and reply-publication recovery on
both reply surfaces; hotfix exercises Jira-fetch recovery.

The local plugin working tree was based on
`0c3faa13600caac74d92a9c8d8a509238b42807e`; the installed `git.cli@0.2.0` payload
inventory SHA-256 was `213d15e625130b13792236cd2f117ac5a2da4cf4af195ff7bce6e090bb498bc7`.
These results cover that local payload and the selected macOS fixtures, not the
unfiltered installed matrix, native Linux, or live provider readiness.

**Experimental source-only publication — narrowed gate approved 2026-11-11.**
The owner explicitly accepted deferring full installed acceptance after review of
the remaining failures. Required final-candidate checks are static, all root and
Cursor/hotfix helper units, unfiltered four-example source validation, all five
hotfix runtime regressions, publication inventory/export parity and independent
Gitleaks, on native macOS ARM64 with the exact public dependencies in
[compatibility](compatibility.md). Commit/fresh-clone tree and mode parity bind
those checks to publication; static CI must pass on the public commit.

**Deferred at the earlier publication:** installed examples, installed authoring fixtures,
peer-helper identity execution, and a repeat full Linux/native matrix. Known
pinned-helper Linux `pidfd_open(EINVAL)` and macOS uncertain-ownership/uncertified
cleanup failures remain follow-up work. Local unpublished dependency repairs are
not release inputs. Historical Linux passes below are not final-byte claims.
No live providers or operational repositories are tested. Ticket delivery commits,
pushes and merges have real effects; test only with disposable repositories and
service projects under separate execution approval.

The fast Ubuntu CI job runs `scripts/check_static.py` on pull requests and pushes
to `main`. On a PR, **Cursor verification retry** checks routing and runs the
installed checker with `--example cursor_ticket_delivery --retry-only` on ARM64
macOS. To run the full export gate, manually dispatch **Workflow checks** on the
release candidate ref. The release job makes Ollama, OpenCode, and Freehand
available on `PATH` for plugin installation checks. Source validation does not
invoke providers.
Both modes use pinned Transist and plugin revisions, synthetic peers and
disposable homes. Teardown receipts are retained for three days.

## Complete candidate maintainer gate

For managed dispatch use [Apple Silicon macOS or Linux x86-64 GNU/Alpine
musl](compatibility.md#managed-dispatch-platforms). Linux ARM64 remains
part of the historical fixture record only. The [#128 hosted GNU check](https://github.com/transist-ai/transist/actions/runs/52285818627/job/161699252170)
at `70aafeb` failed at Bubblewrap's `/proc` mount. The `cc127a6` follow-up
changed CI only. See [#128 checks](https://github.com/transist-ai/transist/pull/128/checks)
for the follow-up results.

Use isolated Python 3.11 with `PYTHONPATH=''` and `PYTHONNOUSERSITE=1`. Install
`requirements-dev.txt`; static binaries are ShellCheck 0.11.0, actionlint 1.7.12
and Gitleaks 8.30.0. Use a real Go toolchain for source/installed checks. Select
verified platform `TRANSIST_BIN` and matching `ADMIN_BIN`, the clean pinned
`PLUGINS_DIR`, and an existing canonical disposable `FIXTURE_BASE` outside source
and dependencies. On macOS use a sandbox-visible sibling `tmp` directory, not
system `/tmp`. On Linux use a dedicated native VM with root-owned exact source
copies for privileged namespace controllers; run ordinary units unprivileged.

Set `PEER_HELPER_SHA256` to the verified pinned plugin helper digest:
`b6ba54b84c042a9286f637fa4adc39756dfe0a899dd17d362f61c9c4e6016f44`.
From the exact exported repository run each command, capturing its exit separately:

```sh
python3 -B scripts/check_static.py
python3 -B -m unittest discover -s tests -p 'test_*.py'
python3 -B -m unittest discover -s examples/cursor_ticket_delivery/tests -p 'test_*.py'
python3 -B -m unittest discover -s examples/hotfix_ticket_delivery/tests -p 'test_*.py'
python3 -B scripts/check_examples.py --fixture-policy --transist "$TRANSIST_BIN" \
  --plugins-dir "$PLUGINS_DIR" --home-base "$FIXTURE_BASE"
python3 -B scripts/check_peer_helper_identity.py --transist "$TRANSIST_BIN" \
  --plugins-dir "$PLUGINS_DIR" --helper-sha256 "$PEER_HELPER_SHA256" \
  --fixture-base "$FIXTURE_BASE"
python3 -B scripts/check_installed_examples.py --transist "$TRANSIST_BIN" \
  --admin-bin "$ADMIN_BIN" --plugins-dir "$PLUGINS_DIR" --fixture-base "$FIXTURE_BASE"
python3 -B examples/hotfix_ticket_delivery/tests/run_runtime_regressions.py \
  --transist "$TRANSIST_BIN" --shell-plugin "$PLUGINS_DIR/plugins/shell" \
  --fixture-base "$FIXTURE_BASE"
python3 -B scripts/check_public_snapshot.py --list
gitleaks dir --redact --no-banner "$EXPORT"
```

The unfiltered installed runner must complete nine examples **and** three authoring
fixtures, including governed and standalone merge scenarios for both delivery
workflows. Require all registered scenarios, zero required
skips, deterministic explanation comparisons and resource teardown. Restore normal
SIGINT handling before launching background children. Keep full evidence outside
public inventory. Fix source failures, regenerate the candidate, and repeat the
entire gate on both platforms; never weaken sandbox policy or assertions.

Source success is not live readiness or execution consent. Real ticket delivery
can mutate repositories, push, merge and affect service data; it needs separate
explicit authorization and operational prerequisites.

## Historical runtime 0.1.1 gate

Two complete serial attempts on each native platform retained separate command
exits against the same 125-file export. Both final attempts passed nine of ten
gates; the unfiltered installed suite failed. These are not release acceptance.

| Gate | macOS ARM64 | Linux ARM64 |
| --- | --- | --- |
| Static, publication inventory, independent secrets scan | Pass | Pass |
| Root / Cursor / hotfix helper tests | 123 / 45 / 14 pass | 123 / 45 / 14 pass |
| All four source checks, pinned peer-helper identity | Pass | Pass |
| Hotfix runtime regressions, including iteration exhaustion | 5/5 pass | 5/5 pass |
| Unfiltered installed examples and authoring fixtures | Incomplete | Incomplete |

Runtime 0.1.1 resolves the earlier bounded-loop exhaustion blocker: the contained
approval guard rejects exhaustion and publication never executes. Both actual CLI
introductory projections and delivery snapshot hashes remain unchanged. All homes
and recipes were newly created; no legacy routing metadata was retrofitted.

The selected public plugin helper remains exactly
`fe7d6bc6279c07f080187b863f73906d2a20362894d1ff2e73d1d48546e81c52`:

- macOS installed attempts fail with `fixture supervisor exited before owned
  cleanup`, unresolved Darwin ownership, and `cleanup_confirmed: false`. Failures
  occurred in Cursor validation and, on the repeat, the introductory edge fixture.
  This does not establish whether a fixture descendant or unrelated process caused
  the uncertainty; it does establish failed teardown acceptance.
- Linux installed attempts fail in `namespace_peers.py:561` with
  `os.pidfd_open(pid)` / `OSError: [Errno 22] Invalid argument`. Subsequent process
  observations are absent. The repeat passed Cursor reject, validation and success
  before failing in required isolation setup. The exact cause of the disappearing
  process observation remains unresolved; no error was suppressed.
- Initial Linux environment failures were separately retained: a preexisting
  regular file at `/dev/null` and a fixture base outside the approved temporary
  roots. After restoring the device and selecting approved `/tmp` storage, the
  complete serial gates still failed at the helper boundaries above.

The installed runner stopped before all four examples and three authoring fixtures
completed. No omitted fixture is counted as passing. Helper/teardown failures must
be resolved before claiming full installed acceptance. The narrowed publication
waiver does not convert failures into passes. Assertions and policy are unchanged.

## Historical runtime 0.1.0 validation

These failed receipts precede adoption of published runtime 0.1.1. Its bounded-loop
fix requires newly compiled recipes in fresh homes, not replay of legacy recipes.
The complete native gate must pass again before acceptance can be claimed.

The first exported snapshot passed static checks, 122 root tests, 45 Cursor helper
tests, 14 hotfix helper tests, peer-helper identity, publication checks and secrets
scans on both native platforms. All four source checks passed on macOS and, after
explicit prerequisite setup, Linux. These are partial results, not final acceptance.

- **Runtime loop exhaustion, both platforms:** hotfix runtime regressions pass
  4/5 scenarios. `iteration-limit` fails with
  `implementation module returned success without approval`. Persisted state shows
  the implementation module succeeded, `require_implementation_approval` was skipped,
  and the outer publication step failed later. The test requires the contained
  approval guard to fail and publication never to execute. Assertions and workflow
  definitions are unchanged. A separate four-step, control-only reproducer on
  both release binaries confirms that `until: 'false'` with `max_iters: 2`
  succeeds while skipping the mandatory post-loop successor. The `until: 'true'`
  control executes that successor. No plugin or delivery fixture is involved:
  compiled exit-edge predicate evaluation does not account for cap completion.
- **Intermittent peer cleanup failure, macOS:** the Cursor `validation` scenario
  failed with
  `fixture supervisor exited before owned cleanup`. The published plugin helper
  records unresolved Darwin process ownership and `cleanup_confirmed: false`.
  One isolated repeat failed; a later unchanged isolated run passed validation
  and certified cleanup, with no unresolved identities in any supervisor report.
  Earlier failed receipts remain failures. Their unresolved identities do not
  establish whether a fixture descendant or unrelated process caused the gap;
  a plugin defect is not proven. Full-gate teardown acceptance remains pending.

Workflow-side repairs resolve real-interpreter fixture shebangs and align the
hotfix runner's runtime/scratch prerequisites with the public baseline. Both Linux
canary runs then pass all five participants. Linux source-only prerequisite
discovery used explicit fail-on-execution provider sentinels; no provider was run.
This does not prove live provider installation or availability.

At that earlier checkpoint, unfiltered installed coverage, complete teardown,
final documented-export and committed-snapshot acceptance were incomplete. The
runtime/plugin dependencies were not modified and no test was weakened or omitted.
Historical runtime `0.1.1` results do not validate the `0.2.0` adoption.
