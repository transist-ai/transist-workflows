# Cursor ticket delivery

## Human request

“Turn this Jira ticket into a reviewed OpenSpec plan and implementation in my
selected repository. Validate it, deliver a draft PR, and retain my review scope
through remediation, retry and PR review before an explicitly governed merge.”

## Deterministic explanation and expected result

`cursor_ticket_delivery@0.3.0` sets `network: {mode: none}` for local work
in the root and modules. This covers working-file checks, document and
review processing, local comment scans, candidate fingerprints, verification
classification and local branch deletion. Fetches remain separate. Scans
require local Git objects. The project verifier can run repository commands;
project commands, checkout and commit hooks must work offline.

The workflow fetches Jira/attachments, prepares and reviews an
OpenSpec plan, implements and reviews changes, verifies alignment, remediates
failed validation within bounds, and delivers a draft PR. Dedicated Git/GitHub
actions own staging, commits, push, replies, awareness comments and squash merge.
Set `EXPLANATION_JSON` to an output file outside this package.

```sh
"$TRANSIST_BIN" workflows explain --path workflow.yaml --format json \
  --home "$AUTHORING_HOME" > "$EXPLANATION_JSON"
"$PYTHON" ../../scripts/explanation_snapshot.py < "$EXPLANATION_JSON"
```

The [historical Step 10 evidence](../../docs/history/revised-workflow-authoring-step-10.md) records
two identical actual CLI reports and their portable Step 9 projection. Full JSON
shows every nested action, gate, document connection, loop bound, authority request
and pinned asset/contract digest. Model prompts and scripts remain opaque behavior;
the explanation neither proves readiness nor authorizes execution.
[The snapshot](explanation.snapshot.json) records definition and
projection hashes reproduced by Transist v0.3.0 for workflow `0.3.0` with six
installed plugins. [Historical release evidence](../../docs/compatibility.md)
covers `0.1.8`, which had 43 blocked process calls under #117.

Expected approved result: reviewed source and `openspec/changes/` deliverables,
commits on the feature branch, a labeled draft PR, exact per-comment outcomes,
typed approval/mergeability evidence, validation or explicit overrides, squash
merge and Jira completion. Rejection stops. Root cleanup runs only on success:
it synchronizes trunk, checks it out and deletes the local feature branch. Failures
retain the checkout and candidate, including after PR creation.

Pre-commit verification routes only a valid empty findings block with a passing
verdict to commit. A failed verdict enters remediation only for concrete
implementation findings; blockers, mixed findings and invalid reports stop with a
diagnostic. Inspect the managed validation report and fix the prerequisite. Retry
an eligible failed producer with `transist runs retry <root-run-id> --home <home>`;
completed approvals and document revisions remain pinned. A classifier retry alone
reuses the already-published report and does **not** rerun OpenSpec; a malformed or
inconclusive report requires a fresh run after resolving its cause.

For an abandoned run, inspect its state, branch, worktree and any Jira/PR effects;
preserve needed work, then clean up local Git state explicitly. `runs cleanup`
cannot invoke a failure branch that is not authored, and local cleanup does not
undo remote effects. Reconcile a retained workspace before another run uses it.

## Prerequisites, readiness, authority, execution

`verification_profile: "off"` (default) skips the project verifier; OpenSpec still
runs and receives an `unmanaged` receipt. To use `"managed"`, bind a project
adapter in [the verifier module](modules/project_verifier.module.yaml) before
packaging. The default adapter reports a setup blocker. The captured Python
entrypoint can wrap a pinned program or an authorized service; run inputs cannot
choose commands, executables, or URLs. For a service, authorize the snapshot handoff
explicitly and verify the exact snapshot, not the last pushed commit.

The adapter runs in the target workspace with `readiness` or `verify` as its
argument. Return one JSON object (up to 4096 bytes) on stdout, with an optional
single-line `diagnostic` (up to 512 UTF-8 bytes, no secrets). Return `passed` to
proceed, `not_passed` for a completed negative check, or `failed` if no reliable
verdict was possible. Readiness must pass before Jira or branch mutation; an
adapter without an early probe may return `passed` for readiness. Timeout,
malformed output, and process failure also block the verifier step. Fix the
prerequisite and retry the same root run. `not_passed` blocks commit and goes to
OpenSpec; only concrete OpenSpec findings can start remediation.

Managed commit requires both verifiers to pass for the same candidate. Its
fingerprint includes tracked and nonignored untracked paths, content, and modes.
Changes during verification or before commit block delivery.

To migrate the draft `docker_make` setup, remove `verification_base_image` from
run inputs and bind the [Device Hub adapter](modules/scripts/device_hub_verifier.py)
with a base image configured in the deployment package. It probes Docker,
Compose, and registry access, then runs `make format`, `make lint` (including
Credo in Device Hub), `make test`, and `make dialyzer`. A formatter rewrite
changes the candidate and blocks commit. The deployment must authorize its exact
Docker endpoint, configuration, and registry access without bypassing the sandbox.
The public example grants none of these resources.

- Use [Transist v0.3.0 and proxy-compatible clients](../../docs/compatibility.md#client-prerequisites).
  Cursor Agent `2026.12.10-878bda3` fails the CONNECT Host check.
  Git requires HTTPS remotes. Keep `openspec_backend: cursor`.
  Workflow and module releases are versioned independently; format identifiers remain `v1`.
- Install exact real `cursor.cli`, `git.cli`, `github.cli`, `jira.rest`, `openspec`
  and `shell` packages into a fresh home. Gate-aware contracts must accept the
  runtime's reviewed decision shape. The GitHub package needs the Step 10 stable
  reply-marker reconciliation repair, including complete bounded reads.
- Python 3, Bash, Git, `gh`, Cursor Agent (`cursor-agent`), `openspec`, authenticated
  provider/GitHub sessions, target build/test tools, and an initialized target
  `openspec/` directory are prerequisites. The workflow does not initialize it.
- Configure `JIRA_AUTH_HEADER` as a runtime secret. Keep credentials out of all
  inputs, documents, prompts and repository files. Copy `inputs.example.yaml`
  outside the package and set the actual repository, ticket, Jira URL, statuses,
  branch/trunk, approval threshold and supported stage-specific model IDs.
  The current Cursor package accepts but ignores its compatibility tool-list and
  reasoning-effort fields; workflow conventions do not narrow full workspace authority.
  An operator/reviewer must make the draft ready in GitHub before merge. A
  Transist override does not make a GitHub draft mergeable.
- Review the fictional Jira host on each Jira invoke before packaging.
  Only managed invokes request HTTPS/443 tunnels, including cleanup sync.
  Root requests full workspace access and Cursor state writes under `~/.cursor`.

First validate authored source with installed contracts and representative inputs.
Then follow [governed use](../../docs/governed-use.md) for administrative packaging,
installation, readiness and exact authorization. Declarations request authority;
policy grants it. Installation creates no run. Fix non-policy prerequisites before
authorization. After readiness passes, obtain execution approval separately before
`workflows run`. Manual feedback uses the current review request ID; Request
changes requires a comment. After the PR review loop, `merge-approval` presents
the PR, approval checks, mergeability and validation report. Governed mode
requires a signed decision before merging. Standalone records a skip and
continues. See [signed merge approval](../../docs/governed-use.md#signed-merge-approval).

## Managed storage and lexical reviews

`jira_attachment_context_max_bytes` caps the combined JSON sent to the model
for Jira attachments. It counts Base64 data, filenames, JSON framing, and the
download manifest. The default is `131072` (128 KiB); valid values are integers
from `1` to `262144`. Overflow stops the run before the Jira status changes.
`attachment_max_bytes` still limits each download separately. Choose a smaller
excerpt or raise the context limit in the inputs for a fresh run.

Ticket JSON, attachment trees, attachment context, plan/review context, model notes,
PR drafts/results, validation reports, remediation bookkeeping, reply state and
reviewer ledgers are root-declared managed documents outside the Git workspace.
Each process action receives private staged copies; successful batches publish
atomically. Failed/canceled actions cannot advance committed heads. Resume keeps
revisions; replay creates a fresh namespace and reruns producers.

The root initializes reviewer context from its own exact metadata `run.id` before
network effects. It never parses a path/ticket, invents an ID, or asks the caller
for one. Children inherit that same ledger; their own IDs distinguish individual
gate scopes. Full reason/actor/timestamp/outcome and reviewed-request metadata are
retained, with exact duplicate detection and 128-decision/64-KiB limits. Exceeding
either bound fails rather than dropping history. The ledger is context, not new
authority or proof of passing tests. A terminal rejection stays in immutable
runtime gate history; execution stops before any subsequent model work.

Plan review snapshots plan and OpenSpec metadata revisions. Local `reviewed_by`
reads enforce that exact approval while exporting root-shared approved handoffs
and copying the approved plan into `openspec/changes/<ticket-slug>/plan.md`.
The first implementation pass uses empty inline-comment context, without scanning
the repository. Only a subsequent implementation-review request for changes
triggers a scan, publishing comment context for the next fresh iteration. Approval
exports the exact reviewed documents without scanning; rejection stops. The
`max_iters: 5` and 16-hour limits remain unchanged, with an explicit post-loop
approval check before downstream validation, commits or PR creation. Stage-specific
models and the prior reviewer ledger remain available across fresh iterations.
PR-review scans remain after PR creation and the request to remediate its review.
Set the optional root input `comment_marker` (for example, `"comment_marker": "review:"`
in the run inputs JSON) to use a different marker in both stages. The default is
`tst:`. The scanner trims surrounding whitespace from the marker, validates it,
and matches it literally, ignoring case, after a supported leading comment
delimiter (for example, `# Review: add a test`). Scan results give source locations
in the `tst_comments` managed document; that identifier is not a workspace filename.
Both scans use `git.cli@0.2.1` changed-file scope. A separate `shell/exec` step
fetches the configured remote's effective PR base into its tracking ref before
branch creation and each implementation scan; new feature branches start at that
ref. The effective base is `pr_base_branch` when set, otherwise `trunk_branch`.
Before a PR scan it fetches that authorized base
after checking it exactly matches the managed PR's actual base. Set that input
explicitly when the PR targets a different branch. Invalid refs, unknown remotes,
base mismatches and fetch failures stop the workflow. The scanner does not fetch;
unchanged files are not scanned and selected files remain subject to its bounds.
Existing feature branches are switched to, not reset or rebased. Inspect an
existing branch's history against the intended PR base before using it; the
workflow does not verify ancestry or distinguish unrelated commits. Success
cleanup force-deletes the local feature branch, including a reused branch.
PR creation uses that same effective base explicitly. Fetch helpers serialize
against other helper fetches in the shared Git common directory; an abandoned
process releases its advisory lock automatically.
Linked worktrees have a Git common directory outside the workspace. They require
explicit runtime policy grants permitting the necessary access to that exact common
directory; if the sandbox cannot grant it, use a standalone checkout. The helper
does not grant access or override protected-path restrictions.

Implementation review similarly snapshots notes, summary and PR body before a
local reviewed export. Those bindings name gates in the **same recipe**; a parent
gate is never pretended visible to a child. A changed revision needs reapproval.
Document review does not snapshot arbitrary Git workspace mutations.

PR review gates are explicit control decisions, with exact evidence revisions:

- Automatic exit requires an open PR, typed approval/merge readiness and current
  Boolean OpenSpec verification. Already-merged PR handling remains explicit.
- The primary gate may override unmet automated checks. Request changes refreshes
  comments/PR state and runs remediation; it is not an approved-document grant.
- If approval/merge checks pass but OpenSpec fails, an awareness comment is upserted.
  Exiting despite the mismatch requires the additional validation-override gate.
  Its request-changes decision vetoes initial approval and starts remediation.
- Post-gate fetches merge pending pre-cutoff requests rather than losing them.
  Completed cycles start a new projection; prior revisions remain inspectable.

Stage-specific models are ordinary module inputs only where needed. Other inputs
are lexically inherited. Repeated invocations use fresh children where authored;
documents remain root-shared and use current action arguments, not stale child
path inputs. Action-bound profiles stay recipe-local, with supported compact
output, invocation history and explicit 64-KiB context/96-KiB prompt budgets.

Attachment trees preserve exact bytes and relative manifests (10 MiB/100 files).
File-only model contracts receive a lossless base64 projection of manifest and
members. Projection over 64 KiB fails before a provider call; the original tree
stays inspectable. Invocation paths are never stored in the manifest.

## Publication, Git isolation and recovery

Only source changes and `openspec/changes/` are workspace deliverables. Managed
operational files need no Git exclusions. A read-only guard still refuses
stageable legacy operational/interaction files before generation and each
`add_all` commit, without editing ignore rules. Model steps must not create
commits, push or copy operational context into the repository.

Explicit reply outcomes cover every actionable comment. Clarification/rejection
replies are formatted locally and published through `github.cli`. Thread resolution
requires all its comments addressed **and** a real committed change; the direct
Boolean commit result controls that plugin input.

After ambiguous publication failure, retry/resume re-enters the real publisher.
It inspects complete bounded conversation and review-comment collections before
any repost, reconciles exact stable markers/body/target, and fails on incomplete
or conflicting evidence. Legacy unmarked identical replies are ambiguous: stop
for operator reconciliation, inspect remote history and retained run evidence,
and do not automatically repost or delete markers/state to force progress.

Independent runs of the same ticket have isolated documents. **Mutations of the
same Git workspace still require coordination.** Local revisions cannot rollback
Git changes or Jira/GitHub effects. Retry/resume retains frozen recipe/assets;
source fixes require a new validated package and fresh run. Preserve immutable
prior installations for rollback and never replace same-version payloads.

## Targeted offline checks

Focused lifecycle execution uses copied implementation graphs, a real local
runtime and shell plugin, and synthetic model/scanner actions. It verifies first
approval, request-changes feedback across fresh children, rejection and early
failure cleanup without contacting providers or launching the installed workflow:

```sh
"$PYTHON" -B ../hotfix_ticket_delivery/tests/run_runtime_regressions.py \
  --transist "$TRANSIST_BIN" --shell-plugin "$SHELL_PLUGIN_PACKAGE" \
  --fixture-base "$FIXTURE_BASE" --example cursor_ticket_delivery \
  --case approve --case request-changes --case reject --case early-failure
```

```sh
"$PYTHON" -B -m unittest discover -s tests -v
"$PYTHON" -B ../../scripts/check_examples.py --fixture-policy --transist "$TRANSIST_BIN" \
  --plugins-dir "$PLUGINS_DIR" --home-base "$SOURCE_CHECK_BASE" \
  --example cursor_ticket_delivery
"$PYTHON" -B ../../scripts/check_installed_examples.py --transist "$TRANSIST_BIN" \
  --admin-bin "$ADMIN_BIN" --plugins-dir "$PLUGINS_DIR" \
  --fixture-base "$FIXTURE_BASE" --example cursor_ticket_delivery
```

See [validation tooling](../../scripts/README.md) for approved storage locations
and finite runner inventories. Fixtures retain real complete plugin payloads,
captured source assets and full workflow graphs; only external peers are fake.
The historical unfiltered [Step 12 matrix](../../docs/history/revised-workflow-authoring-step-12.md)
passes on native Linux arm64 and Apple Silicon macOS, including all 11 Cursor
roots and all four conversation/thread lost-response retry/resume cases without
duplicate posts. The accepted local commits are unpushed. Fake-peer evidence does
not establish public fetchability, authenticated real-provider execution or
governed publisher distribution.
