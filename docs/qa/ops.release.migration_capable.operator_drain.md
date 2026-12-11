# Reversible Direct Operator Writer Drain

Design and isolated rehearsal only. Do not install. Production now
shares the web-service identity with the operator; a wrapper, SQLite
lock or ingress fence cannot remove that identity's filesystem rights.

## Required Isolation

- Use a non-login runtime identity for the data plane and a separate
  operator identity with no write access to the protected data,
  service identity, trusted launcher, gate, journal or their parents.
  Inspect directory ownership and replacement rights as well as the
  file modes. Include SQLite, WAL/SHM/journal, media and any private
  ledgers; include writable ancestor directories, alternate mounts,
  ACLs, inherited descriptors, service invocation rights and other
  aliases in the live design review. A runtime-owned directory under
  an operator-writable ancestor is not a boundary.
- Separate the coordinator from both principals. It alone publishes
  the root-owned grant and has narrowly scoped authority over the
  real release state. Treat root, arbitrary runtime-code modification,
  delegation to the runtime user, and other privileged launchers as
  separate writer capabilities, not as constrained operator actions.
  Existing production identity migration and break-glass design require
  separate approval; do not just change existing data ownership or
  reassign a still-live principal.
- Admit only reviewed operation identities mapped to fixed code, an
  explicit input schema, and a trusted execution environment. Never
  delegate a shell, arbitrary Django command, executable or output
  path. Hold the admission slot across the complete lifetime of
  admitted work. A production supervisor must prove its whole process
  group ended normally, with durable outcome evidence and no remaining
  runtime credentials, writable descriptors, or ambiguous outcomes.

## Transition

1. Close manual admission durably before draining. Check the positive
   manual and common grants inside the supervised admission slot. A
   caller that sampled both grants open while holding that slot is
   already admitted, even if it starts work just after close; a caller
   arriving after close sees denial. Wait until prior work finishes;
   never treat timeout, controller loss or lack of visibility as proof.
2. The existing Linux adapter requires a complete drained inventory
   even before it acquires a web/payment fence. Feed it a concrete
   direct-operator observation only after manual closure and drain,
   and keep unclassified external or privileged sources outside the
   ready set. Use the existing retained lease, journal and verification
   contract. Do not create a competing release transaction.
3. Interrupted closure stays closed. After enclosing lease creation,
   recover that exact lease and original inventory. Before that point
   the durable manual denial persists, but there is no release lease
   yet. Health, the journal and destination must reconcile before
   reopening; an incomplete or ambiguous return stays closed.
4. Reopen web/payment through the approved release path, then allow
   a separate manual open only against the same verified destination,
   healthy service, completed journal and explicit authorization.
   Recheck under the existing locks. Reversal restores supervised
   admission, never unrestricted operator filesystem permissions.

## Rehearsal Boundary

The disposable Linux fixture uses actual enforcement for a synthetic
SQLite and media tree and Linux child UIDs. It models one allowlisted,
foreground job whose inherited lock survives controller exit; it is
not an operator-facing broker and does not provide production-grade job
outcome tracking or arbitrary descendant handling. Its manual grant,
make-believe journal and synthetic destination identity are fixture
only. The existing web/payment adapter and OperationalAdapter run
without a production entrypoint. The fixture does not exercise live
identity cutover, active old operator sessions, production backup
permissions, scheduler or cloud writers, or a real migration.
