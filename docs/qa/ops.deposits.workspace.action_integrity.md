# Deposit Workspace Action Containment

- Feature: `ops.deposits.workspace.action_integrity`. Owner: Finance Operations.
- Review application: `83bb3867b391d064da52758d3fc920b1dd1fc81a`. Local only.
- [Original audit](https://github.com/pzg8794/MLADIS/blob/99f6099937c6eb100fbe666fd72082c4b52ef160/docs/qa/ops.deposits.workspace.action_integrity.md).
- [Restricted Drive containment QA](https://drive.google.com/file/d/1gxdnB5pn78IdgRq1tRF2MiQI3fvtZQ9r/view):
  `73863` bytes, SHA-256 `c3148db6202138bc896cc5b61fb9c609f4c7fd4348b8e4e4af3317697f19d251`. Same protected feature
  folder, checksum and named-user permissions verified on 2026-12-10.

Both unsupported deposit financial controls are disabled with a visible
and programmatic explanation. Stale requests fail with a controlled error
before any hold lookup or write. All record fields, including notes and
timestamps, remain unchanged. Admin, existing provider lifecycle,
reconciliation and guest-action behavior are not modified.

23 focused and 434 composed tests passed. Django checks, migration drift,
collectstatic and the frontend build passed. Chromium at 1440/834/390
verified disabled controls for both record types with no browser
exceptions, overflow or writes. No provider calls or deployment.
