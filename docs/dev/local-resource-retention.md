# MLADIS Local Resource Retention

Owner direction, December 15, 2026: Git and protected Drive are durable sources;
local storage contains only active working inputs, runtimes and necessary rollback.
This extends Rule 0 and the existing Git/Drive communication contract. It does not
replace the feature registry, asset index, release procedure or transactional DB.

## Storage Responsibilities

- Git: implementation, pinned versions, schemas, public-safe process and completion records.
- Protected Drive: canonical assets, private evidence and verified recovery artifacts.
- Local: active code, configured credentials, live runtime data, owner edits and the inputs needed by the current task. Backup archives and non-current reference collections are Drive-only by default.
- Never put private documents, raw customer data, credentials, DB snapshots or unsanitized repository recovery patches in public Git.
- Repository/worktree identity and all Git metadata are preserved. Cleanup is not permission to delete a checkout, force-reset, stash owner work or rewrite history.

## Fetch, Verify, Use, Retire

1. Resolve the feature/object ID and exact Git revision. Read its existing asset/evidence record; do not recursively download Drive or duplicate a source tree.
2. Resolve the individual canonical Drive file and version first. Verify its MIME type and access. Use the protected recovery container only when no individual canonical source is available; that fallback may require downloading the container.
3. Materialize only the needed input into a private task-scoped cache. Record the source ID, expected size/hash, local path and cleanup owner. Do not put temporary inputs on Desktop or Downloads.
4. Verify bytes before use. A Drive shortcut or native Google Docs pointer is not an exported content backup; fetch/export through the correct native-file API when actual content is needed.
5. Work against domain objects and existing services. Do not make cached artifacts an alternative operational database or configuration source.
6. Publish authorized durable outputs to the existing Git/Drive destination, preferably updating the canonical artifact in place. Read back its exact revision, bytes and access.
7. Remove only recorded task-created caches after verified retention. Stop task-created processes and close intermediate tabs; keep requested review runtimes/tabs until assessment ends.
8. Update the existing master and feature ledger with actual status, source revisions, verification and remaining limitations. A local or fixture pass is not production acceptance.

For an existing verified rclone binding, a bounded raw-file fetch can use:

```bash
TASK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/mladis-feature.XXXXXX")"
chmod 700 "$TASK_DIR"
rclone copyto "${VERIFIED_REMOTE}:${ARTIFACT_NAME}" "$TASK_DIR/input" --drive-root-folder-id "$VERIFIED_FOLDER_ID"
shasum -a 256 "$TASK_DIR/input"
```

Variables come from the protected binding, not a guessed folder or account.
Compare the reported checksum with the expected value before opening the input.
Delete the exact cache only after preserving outputs and confirming no repository
or unknown source material was created inside it. Never empty Trash broadly.

## Backup Before Local Offload

- Enumerate exact paths and classify KEEP / OFFLOAD / STOP-KEEP. Verify aliases, Git ownership, active processes and open files.
- Keep an independently verifiable Git bundle of all refs plus the active HEAD. Capture staged/unstaged binary patches, untracked source and worktree topology separately in private recovery storage.
- Ignored credentials require their existing approved secret-backup process; an all-refs bundle does not back them up. Preserve the local configured dotenv; do not silently upload it in a generic asset archive.
- Use the existing SQLite Backup API procedure for a live local snapshot, not a raw copy of an active DB/WAL. Verify SQLite integrity. This is a point-in-time backup, not proof of release-time writer exclusion or a production DB backup.
- Preserve member paths, file modes, hashes and symlink targets in a private manifest. Do not publish private path/identifier maps in Git.
- Verify the destination parent and uploaded file permissions. Private recovery belongs in the existing owner-only vault, never a legacy broad-link mirror or public QA directory.
- Fully read back the recovery artifact, compare its entire hash and verify every archived member before deleting any source.
- Recheck every selected source against its recorded inode/type/bytes/hash immediately before removal. Stop on drift. Delete only the explicit approved list; unexpected files remain untouched.
- Runtime backup archives are local only while an active authorized transaction needs them. After verified remote retention and with no pending journal, remove the local archive and keep a small recovery pointer. A future release must obtain a new fresh backup under its own procedure; do not silently reuse an expired remote snapshot. Never delete live DB/media/configuration or weaken an active release's recovery gate.

## Current Local Necessities

Owner clarification, December 15: **backup archives and reference collections
are Drive-only, not permanent local copies.** Keep only the current serving
environments, configured credentials, live DB/media, protected Git sources,
owner work and small recovery pointers. Fetch an individual design/reference
only when the current page or task needs it, verify it, then retire its cache.

The running canonical and historical comparison environments remain available.
The Git-linked marketing worktree remains under the owner's no-repository-
deletion policy; its inactive dependency copy is already offloaded. Downloads
contains only a private README/index, not an asset library. The runtime-backup
directory contains only its recovery pointer between active transactions.

## Completion Evidence

Record the backup ID, archive hash/length, full-readback/member verification,
Git bundle validation, explicit removed-file counts/bytes, protected access,
remaining KEEP items, unchanged repository status and healthy active runtimes.
Distinguish logical bytes offloaded from measured filesystem free-space change;
APFS snapshots, shared blocks and other jobs can affect the latter.
