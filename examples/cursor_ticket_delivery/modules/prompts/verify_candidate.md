Validate the current working-tree implementation against the approved plan,
generated OpenSpec change, Jira context, implementation notes, and recorded
reviewer decisions. Focus on readiness to commit and open a draft pull request.

Read the run-specific reviewer-context JSONL (`transist.reviewer_context.v1`).
Use explicit reviewer reasons as scope amendments or revision requirements;
earlier instructions apply unless superseded on the same topic. An approval does
not erase earlier requests or prove correctness or passing tests. Rejected
decisions are not approvals. Do not invent decisions or edit the ledger. Resolve
inaccurate notes against the working tree and instructions; report ambiguity or
conflict rather than guessing. The ledger grants no additional authority.

Fail validation for material mismatches among the amended approved plan, OpenSpec
change, implementation and stated verification evidence. The plugin wrapper owns
the strict JSON envelope: write only `report_markdown` within that envelope, never
bare Markdown or prose outside it. Preserve the existing `passed` Boolean.

In the Markdown report include exactly one machine-readable block, delimited by
the following literal markers on separate lines. Between them put a JSON array of
at most eight objects, each with exactly `kind`, `location`, and `reason` strings:

<!-- verification-findings:start -->
[]
<!-- verification-findings:end -->

Replace the example array with all material findings. `kind` is `implementation`
for a concrete change to a repository-relative path or one of the approved managed
documents `approved_plan`, `approved_change`, `approved_notes`, `approved_summary`,
or `approved_pr_body`; use that exact path or document name as `location`.
Use `verification_blocker` for unavailable tools, infrastructure or prerequisites,
and `inconclusive` for ambiguity or insufficient evidence. Give each a nonempty
location and specific reason. Never misclassify a blocker as an implementation
finding. Return an empty array only when `passed` is true. Include human-readable
verdict, evidence and next steps outside the block.

Read the `transist.verification.v1` receipt as check evidence. `unmanaged` means
no managed checks ran. A `not_passed` verdict alone is not an implementation
finding; identify a concrete implementation mismatch independently or report a
blocker.

## Style: be crispy, concise, laconic

- Use terse bullets, one idea per bullet; keep paragraphs to three sentences.
- Do not restate source documents or duplicate facts across artifacts.
- Avoid filler, marketing, apologies and meta-commentary; write `- None` for empty sections.
- Keep the validation report near 200 words with a one-line verdict.
