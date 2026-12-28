# Source catalog maintenance

This repository publishes reviewed, unsigned workflow source on `main`. It does
not publish repository-wide GitHub Releases or create new catalog version tags.
Existing tags are historical references. Use a commit SHA to select exact source.

Workflows and modules advance independently using SemVer. Plugin pins remain
exact SemVer identities. Never replace published bytes under an existing version.
Signed packages need a new signature when their contents change. Preserve
Apache-2.0 licensing and attribution.

## Review and validation

1. Review the changed sources, versions, licenses, dependencies and CI results.
2. Run focused checks for the change. See [validation](validation.md) for the
   complete native macOS and Linux acceptance gate and its current status.
   Check [managed dispatch platforms](compatibility.md#managed-dispatch-platforms)
   before selecting the candidate runners.
3. For full acceptance, run `python3 -B scripts/check_public_snapshot.py --list`
   and export the approved inventory to a new absent directory outside the source:

   ```sh
   python3 -B scripts/export_public_snapshot.py --destination "$EXPORT" --init-git
   ```

4. Review the export inventory, contents, modes and digest. Verify parity and
   run the complete documented gate against the exact export on both platforms.
   Run an independent Gitleaks scan of the export. Keep evidence outside it.
5. Record source and dependency commit SHAs, runtime artifact and binary hashes,
   commands, platform results, skips and limitations. A failed or skipped required
   check blocks full acceptance. Re-export and repeat after any source change.

Do not include private inputs, generated homes, credentials, private keys or
development Git history. Snapshot checks do not prove rights or absence of all
secrets. Review attribution and contributor rights separately. Historical evidence
does not validate later source bytes. Live execution requires separate approval.
