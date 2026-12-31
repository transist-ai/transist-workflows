# Hotfix ticket delivery

## Human request

“Implement this Jira ticket in my selected repository. Let me review implementation
revisions, then use explicit Git/GitHub steps to commit, push, review and merge.”

## Deterministic explanation and expected result

`hotfix_ticket_delivery@0.3.1` sets `network: {mode: none}` for local work
in the root and five modules. This covers working-file checks, document and
review processing, local comment scans and local branch deletion. Fetches
remain separate. Scans require local Git objects. Checkout and commit hooks
must work offline.

The implementation, PR draft and review-change steps allow Copilot Business
model discovery through `api.business.githubcopilot.com:443`. Review this
additional tunnel grant when upgrading.

The workflow fetches the issue and an attachment tree, optionally
drafts an advisory plan with Freehand, implements
the fix with Copilot, waits at implementation review, commits/pushes, drafts an
ordinary PR, and runs bounded PR review/remediation before squash merge and Jira
completion. It does not generate an OpenSpec plan or claim automated validation
of the implementation. Dedicated actions own commits, publication and cleanup.

Generate the explanation from the exact reviewed source and installed contracts:
set `EXPLANATION_JSON` to a file outside this package.

```sh
"$TRANSIST_BIN" workflows explain --path workflow.yaml --format json \
  --home "$AUTHORING_HOME" > "$EXPLANATION_JSON"
"$PYTHON" ../../scripts/explanation_snapshot.py < "$EXPLANATION_JSON"
```

The [historical Step 10 evidence](../../docs/history/revised-workflow-authoring-step-10.md) records
two identical actual CLI reports and their portable Step 9 projection. Full JSON
includes nested module steps, gates, bounds, authority and asset/contract digests.
[The snapshot](explanation.snapshot.json) records definition and
projection hashes reproduced by Transist v0.3.0 for workflow `0.3.1` with six
installed plugins. [Historical release evidence](../../docs/compatibility.md)
covers `0.2.4`, which had 30 blocked process calls under #117.
Prompts and scripts remain opaque external behavior. An explanation is neither
readiness nor permission to execute.

Expected result after approved execution: intended source changes committed to a
feature branch, an AI-assisted non-draft PR, explicit PR review decisions or typed
approval/mergeability checks, squash merge, Jira completion, and retained runtime
history/documents. Rejection stops the run. Authored cleanup runs automatically on
success or failure. PR-based trunk synchronization runs only after successful
delivery; early failure cleanup never reads an unpublished PR document. Both
outcomes check out trunk and remove the local feature branch. `runs cleanup`
recovers unfinished or failed cleanup; inspect saved state before using it.

## Prerequisites and authority

- [Transist v0.3.0 and proxy-compatible clients](../../docs/compatibility.md#client-prerequisites).
  Use HTTPS Git remotes and exact pins including `freehand.cli@0.1.2`.
- Real selected `git.cli`, `github.cli`, `github.copilot.cli`, `jira.rest` and
  `shell` packages. The GitHub package must include publication reconciliation;
  gate-aware contracts must accept the runtime's exact reviewed decision shape.
- Python 3, Bash, Git, authenticated `gh`/Copilot, target-repository build/test tools,
  and credentials permitting the declared Jira/GitHub effects.
- `JIRA_AUTH_HEADER` is a runtime secret reference, never an input or persisted file.
  Copy `inputs.example.yaml` outside the package; set the actual repository, ticket,
  Jira URL, branch/trunk, statuses, models and approval count.
- Review the fictional Jira host on each Jira invoke before packaging.
  The root requests full workspace access. Only managed invokes request
  HTTPS/443 tunnels, including cleanup sync. A
  declaration requests authority; governed policy must grant it separately.

Install reviewed dependencies into a fresh authoring home, then check unbound and
with representative inputs. For governed delivery follow [governed use](../../docs/governed-use.md):
package/sign administratively, install, check readiness, review exact authority,
authorize if appropriate, then recheck readiness. Installation creates no run and
grants no authority. Obtain execution approval separately before `workflows run`.
Manual feedback uses the current review request ID; Request changes requires a
comment. After the PR review loop, `merge-approval` presents the PR, approval
checks and mergeability. Governed mode requires a signed decision before
merging. Standalone records a skip and continues.
See [signed merge approval](../../docs/governed-use.md#signed-merge-approval).

### Optional Freehand planning

Set `enable_planning: true` to call OpenAI Responses through Freehand after branch
selection and before Copilot implements the fix. Install Freehand `0.1.3` on
`PATH`, provide `FREEHAND_API_KEY` through the runtime secret provider, and grant
the new step's requested authority. It uses `gpt-6.2-sol` with `high` reasoning
by default. Override with `planning_model`, `planning_reasoning_effort`, or
`planning_timeout_ms` (default: 180000).

The planner reads the Jira issue and attachment projection and can inspect the
workspace read-only. This sends task data to OpenAI. The only requested
tunnel is `https://api.openai.com:443`. Review grants again when enabling it.
Freehand limits each context file to 64 KiB and the composed task to 96 KiB.
An oversized context or failed planner stops before implementation. The plan
is saved in the 16 KiB managed `hotfix_plan` document. With planning off, Copilot
gets an empty plan and the planner is skipped.

`implement_fix` defaults to `gpt-6.1-terra` with `medium` reasoning. Override it
with `implementation_model` and `implementation_reasoning_effort`. Use
`pr_draft_model` / `pr_draft_reasoning_effort` for the PR body and
`review_remediation_model` / `review_remediation_reasoning_effort` for review
changes. Replace the old shared `copilot_model` and `copilot_reasoning_effort`
inputs when moving to `0.2.0`. The plan is advisory; implementation review
still decides which changes can proceed.

## Managed documents and review boundaries

All ticket payloads, attachment bytes, projected attachment context, model notes,
summary/PR drafts, PR/check results, pending review requests, feedback and the
reviewer ledger are root-declared managed documents **outside Git**. Process
actions receive invocation-private staged paths. A successful invocation publishes
its document batch atomically; failure/cancellation leaves committed heads intact.
Resume retains revisions. Replay initializes a fresh namespace and root identity.

The root initializer reads its own runtime metadata `run.id` exactly once before
network effects. Children update the inherited ledger; their own invocation IDs
remain in individual decision scopes and never replace the root header. There is
no caller-generated ledger identity or storage prefix. Missing/malformed metadata
fails closed. Exact actor, reason, timestamp, decision identity and reviewed scope
are retained, bounded to 128 decisions and 64 KiB; overflow fails without truncation.
The ledger is model context, not authority. Terminal rejected decisions remain in
the runtime's immutable gate history; no post-rejection model work runs.

The first implementation pass receives empty inline-comment context and does not
scan the repository. After implementation review requests
changes, the workflow scans the reviewed working tree and publishes complete
inline-comment context for the next implementation pass. Approval exits without
scanning; rejection stops without further model or scanner work. Each pass has a
fresh child identity and inherits the published reviewer ledger and comments.
The `max_iters: 5` and 16-hour bounds are unchanged. An explicit approval check
after the loop prevents exhaustion from advancing to commit or PR creation.
Set the optional root input `comment_marker` (for example, `"comment_marker": "review:"`
in the run inputs JSON) to use a different marker in implementation and PR review.
The default is `tst:`. The scanner trims surrounding whitespace from the marker,
validates it, and matches it literally, ignoring case, after a supported leading
comment delimiter (for example, `# Review: add a test`). Scan results give source
locations in the `tst_comments` managed document; that identifier is not a
workspace filename.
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
workflow does not verify ancestry or distinguish unrelated commits. Success and
failure cleanup force-delete the local feature branch, including a reused branch.
PR creation uses that same effective base explicitly. Fetch helpers serialize
against other helper fetches in the shared Git common directory; an abandoned
process releases its advisory lock automatically.
Linked worktrees have a Git common directory outside the workspace. They require
explicit runtime policy grants permitting the necessary access to that exact common
directory; if the sandbox cannot grant it, use a standalone checkout. The helper
does not grant access or override protected-path restrictions.

Implementation review snapshots notes, summary and PR-body revisions. A local
export step reads those exact revisions with `reviewed_by: review_implementation`
and publishes explicit root-shared handoff documents. Parent/child gates are not
treated as lexically interchangeable. A new model revision needs a new review.
Reviewing these documents does not snapshot or approve arbitrary workspace bytes.

The PR review gate reviews the exact pending requests, PR and check evidence. It
is an intentional control override: approve exits despite unmet automatic checks;
request changes refreshes and remediates; reject stops. Request changes is not an
approved-document read grant. Post-gate projection merges pending pre-cutoff
requests with the fresh fetch rather than replacing them. Completed cycles start
new projections, preserving old evidence as immutable revisions.

Attachment trees retain relative manifests and exact bytes. Because the model
actions accept files, a bounded, lossless base64 projection supplies manifest and
member bytes as context; over 64 KiB fails before the model call. The original
10 MiB/100-file tree remains inspectable. No staged path is saved in a manifest.

## Workspace and recovery

Only intentional source changes belong in the target repository. No ignore rule
is needed for managed documents. The pre-generation/pre-commit guard still rejects
stageable legacy `.transist`/interaction files; it never edits exclusions. Agent
steps must not copy operational data into the workspace or commit/push themselves.

Two independent runs of the same ticket have isolated documents, **but mutations
of the same Git workspace still require coordination**. Managed documents do not
rollback Git mutations or external Jira/GitHub effects. Retry uses the frozen
recipe/assets; source fixes require fresh validated bytes and a fresh run.

Use `runs show`, `runs preflight` and `runs tail` before retry/resume, and inspect
exact document revisions through the runtime inspection surfaces. Preserve old
immutable installations for rollback; never replace same-version payloads.

## Targeted offline validation

For focused lifecycle execution coverage with synthetic model/scanner actions,
run the explicit fixture runner below. It uses fresh standalone homes under the
catalog's existing `tmp` directory, the real shell plugin, real gates and exact
document-review checks; it never executes the installed operational workflow.

```sh
"$PYTHON" -B tests/run_runtime_regressions.py \
  --transist "$TRANSIST_BIN" --shell-plugin "$SHELL_PLUGIN_PACKAGE" \
  --fixture-base "$FIXTURE_BASE"
```

```sh
"$PYTHON" -B -m unittest discover -s tests -v
"$PYTHON" -B ../../scripts/check_examples.py --fixture-policy --transist "$TRANSIST_BIN" \
  --plugins-dir "$PLUGINS_DIR" --home-base "$SOURCE_CHECK_BASE" \
  --example hotfix_ticket_delivery
"$PYTHON" -B ../../scripts/check_installed_examples.py --transist "$TRANSIST_BIN" \
  --admin-bin "$ADMIN_BIN" --plugins-dir "$PLUGINS_DIR" \
  --fixture-base "$FIXTURE_BASE" --example hotfix_ticket_delivery
```

Source checker storage must use its documented approved base; see
[validation tooling](../../scripts/README.md). Installed fixtures use complete real
packages and actual workflow graphs with deterministic fake peers. The unfiltered
[historical Step 12 matrix](../../docs/history/revised-workflow-authoring-step-12.md) passed all eight
hotfix roots on both native Linux arm64 and Apple Silicon macOS. Accepted local
commits are unpushed; these checks imply neither public fetchability nor
authenticated real-provider execution or governed publisher distribution.
