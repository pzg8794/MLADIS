# ops.properties.workspace | Booking.Resource.Property

2026-12-18 | Canonical local only. Start bb44395d0d5d0a1f173397afd89392d99ad9a9af on existing approved
codex/calendar-operational-20261215; local b9d78a2029761645d2e5736fc0344beba55c6b18. Scope: Properties
service, form, controller, templates, page styles, navigation handoffs,
registry export, tests, and corresponding Git/Drive records. Preserve existing
BookableItem identities and shared physical inventory. No live record edits,
auth, schema, provider, financial, scheduler, or production changes.
Check staff permissions, validation and stale edits, photos, rates, searches,
record links, responsive browser and reference integrity before activation.
Stop on drift, incorrect identity, mixed objects, unsafe grants or test failures.

## Property composition and lifecycle

One Booking neuron, three BookableItem listings. Website reads and edits the existing
Django objects. STAYS and the existing post-save collection remain authoritative;
no GitHub or Drive access is needed to serve a page. Local prices are Calendar
base rates, not live Airbnb quotes. A missing rate is not a zero. The combined
offer has its own channel ID, ratings, photos and history; availability uses
its physical_components relation, never a third apartment. No copied guest rows.

Parent: [MLADIS-Properties](https://github.com/pzg8794/MLADIS-Properties/tree/b893187ef4785fb68164fec2c3ef44db442f56ac)
(private, three mode 160000 gitlinks; separate Drive folder and SHA-256 per child).
- [G-101](https://github.com/pzg8794/MLADIS-Property-G-101/tree/67fe3fe094e133bde13661f6b326c8b0092c306c): 67fe3fe094e133bde13661f6b326c8b0092c306c (G-101).
- [G-102](https://github.com/pzg8794/MLADIS-Property-G-102/tree/5297b780731a88906e053900b5c4612384b8d346): 5297b780731a88906e053900b5c4612384b8d346 (G-102).
- [G-101-G-102](https://github.com/pzg8794/MLADIS-Property-G-101-G-102/tree/7926539cc625ce8cf21454d6dd380feb09578003): 7926539cc625ce8cf21454d6dd380feb09578003 (G-101 + G-102).

1. Review bindings.json under docs/architecture/booking-neuron/ops.properties. Each external listing has its own repository,
   including overlapping products. Register future listings with independent IDs and
   protected folders before including them. Do not infer identity from card order.
2. From the repository root, with the intended local read-only database configured,
   run `python airbnb_agent/manage.py export_property_registry docs/architecture/booking-neuron/ops.properties/bindings.json`.
   The command checks IDs, slugs and components in one read transaction. Review only
   the returned fields; never include raw database files, channel URLs, guest records,
   feed addresses or credentials. For each child, serialize its object with sorted
   keys, two-space indentation, UTF-8 and one final newline. Collected = STAYS
   provenance, prepared = listing facts, mined = physical dependency projection.
3. Skip unchanged child hashes. For changed children commit only the reviewed
   snapshot, mirror to a new protected version, verify bytes and ACL, then advance
   parent index and gitlinks together and refresh the stage references. This is a
   reviewed export, not a per-save remote sync. Read a prior parent SHA for historical
   recovery. Never write snapshots over current bookings.
4. Reproduce: bookings.test_ops_properties_workspace with QA_OUTPUT in temporary
   storage, QA_NODE, QA_PLAYWRIGHT and QA_CHROME. Browser is restricted to the
   disposable loopback instance. Run changes only against synthetic fixtures.
   The first fixture lacked required MaintenanceEvent.created_by; assigned the
   test manager. Replaced blocked external test photos with local assets and
   asserted decoded images. No validation or external permissions were relaxed.

## Verification

93 passed: property workspace, sidebar contract, calendar workspace, reservation
entry, ops navigation, ops route permissions and guest workspace. System check
clean; migration dry run no changes. Chromium 1440/834/390: tab counts, search,
empty and clear, next/previous, compare, photos, detail, rules, maintenance,
draft create, edit, cancel, resize, internal link responses and Airbnb destination
identity. No third-party session or external listing edited. No new schema.
Manager writes require Django add/change permissions and CSRF; stale edits fail.
Public URL, channel, ratings and inventory links aren't editable here. Local
rollback: revert only the Properties delta on the matching parent, retaining
unrelated edits, runtime files and live records. No production release.

## Automatic publishing | ops.properties.workspace | 2026-12-18

Scope: local Properties only. Clean codex/calendar-operational-20261215
b46db7a08733ed549602ab7d8ca134905006d2c7; canonical local fd8330058744d587b165f268b218dd49504876f9 with unchanged
owner edits. 31 pre-existing worktrees, zero stashes. Work limited to listing
export, signals, queue, publisher, tests and SDLC records. No schema, production,
calendar schedule, authentication or financial changes. Verify all three children,
parent, permissions and backup, rollback suppression, retry, deduplication and
local health. Stop publication on unexpected source, target, permission or identity.
