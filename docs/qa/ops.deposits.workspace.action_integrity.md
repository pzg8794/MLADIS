# Deposit Workspace Action Integrity

- Feature: `ops.deposits.workspace.action_integrity`. Owner: Finance Operations.
- Status: synthetic audit verified; current financial controls fail integrity
  review. No application change.
- [Restricted Drive QA](https://drive.google.com/file/d/1h0xShIYvUfwvivEhuHeqoG3-OMbzVpRb/view):
  `240115` bytes, SHA-256 `e36f622ac1b6896aa47efbeb3db7891c14902b6093eb910a7e0e985cc2839e60`.
  Correct parent and named-user permissions read back on 2026-12-10.

Staff workspace actions can change local hold status without corresponding
provider confirmation. Capturing, releasing, refunding and notification
behavior were not exercised against a provider. The staged audit used only
fixture records in an isolated database, and the staff CSRF check passed.

Read-only browser selection and linked payment verified at 1440/834/390.
Summary currency and authorization labels, expiry provenance and deposit
receipt availability remain separate gaps.

Recommended first correction: make the unsupported approval and release
actions unavailable in the workspace and service until the provider-backed
behavior is separately authorized and verified. Preserve existing admin,
provider lifecycle and staff/CSRF protection. No serving change.
