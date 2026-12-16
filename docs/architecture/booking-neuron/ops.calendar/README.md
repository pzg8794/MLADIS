# Booking / Calendar

[Versioned entry point](index.json) | [Restricted Calendar folder](https://drive.google.com/drive/folders/11bvTYnq4YwShrQ0YSml5GeR_ik0ksxyf) | [Local QA](../../../qa/ops.calendar.workspace.md)

Calendar owns this directory and the corresponding Drive scope. It composes
the existing navigation, block and price-override ledger entries. Git versions
the contracts and receipts. Drive holds the scoped evidence and approved data.
Django owns transactions. The [operator runbook](../../../admin-business-calendar.md)
describes one-click Airbnb imports and the separate post-commit Calendar mirror.

| Stage | Resolve | Update boundary |
| --- | --- | --- |
| [collected](collected/index.json) | Existing BOOKINGS and STAYS collection IDs, checksums and source model paths | Metadata only. Check modified time and digest; do not silently substitute historical exports for current data. |
| [prepared](prepared/index.json) | Rolling 12-month guest-free projection | Require one row per stay/date. Missing price is null. Match the collected receipt before using the snapshot. |
| [mined](mined/index.json) | References to existing analytics, their inputs and interpretation | Do not copy guest rankings, materialize another database or train a new model. |

## Version and recovery

1. Read the master link at its pinned Git revision and resolve paths relative
   to the directory containing each index. Use each exact Drive ID, never a
   recursive search. Match the named-user restriction before retrieval.
2. Check schema, application revision, period, input version, byte length and
   SHA-256. Skip a verified unchanged artifact. An unchanged old export does
   not prove unchanged live data. A missing or mismatched reference is stale.
3. Publish a new version only for changed inputs or contracts. Validate the
   protected file by ID after upload. Update affected references, QA, ledger
   and master together. Keep old IDs recoverable from prior Git commits.
4. Resolve the live staff API for operational decisions. Only canonical local
   mirrors Calendar. Read current.json by the stage IDs, not the v1 samples.
   The v2 receipt records one point in time; later writes change the live hashes.
   Remove task-local downloads after verification.
