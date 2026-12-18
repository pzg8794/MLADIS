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
   parent index and gitlinks together and refresh the stage references. This was the initial
   manual bootstrap. See Automatic publishing below for the current save path. Read a prior parent SHA for historical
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

### Operating procedure

Local implementation f95f71bb2433b683b279626541da9f6ec64daf82, canonical runtime b4303df3523a6cc548403796b7242d374e16985c.
Supersedes the manual publish step for the three bound listings. No credentials
or Drive IDs are loaded from user input. Installed local-only job:
`~/Library/LaunchAgents/com.mladis.properties-sync.plist`. The existing Mac
session runs the canonical virtualenv with `python -EsB manage.py sync_property_registry`
in airbnb_agent. WatchPaths = ~/.mladis-properties/pending, RunAtLoad,
300-second retry interval, 20-second launch throttle. Local Mac must be awake
with owner logged in, authenticated private gh and rclone access. Not Linux or
production. No browser, Codex, database migration or new credentials needed.

1. Django post_save and gallery deletion/inventory events register an on_commit
   callback. Only the bound default checkout and database can publish. Save
   captures the latest committed three-listing projection in an owner-only spool,
   not a chronology of intermediate field changes. Transactions roll back without
   publishing. Identical consecutive projections coalesce. A rescan marker and
   six-hour reconciler catch capture failures and changes bypassing signals.
   Existing event log remains separate; unbound new listings require registration.
2. A single publisher checks binding identities, five named Drive principals and
   roles, immutable Git baselines and private destinations. It writes versioned
   listing JSON and verifies SHA-256/size before fast-forwarding changed private
   child branches. Content digest covers listing text, cover and gallery ordering
   without copying image URLs. Only the approved field projection is mirrored,
   not a full media or database backup. Never publish secrets in listing fields.
3. Parent main/index.json and gitlinks in MLADIS-Properties advance together
   after child verification. Drive current pointers: individual, collected,
   prepared, mined, then parent last. The app repository's pinned stage files are
   historical checkpoints, not moving branches. Resolve current data using one
   parent revision. During a partial publish, use the last verified pin and its
   immutable objects, not a mixture of independent main branches. No distributed
   atomicity across providers. The publisher handles interrupted retries without
   force-pushing. No remote write on a duplicate queue replay.
4. Check launchctl print gui/$(id -u)/com.mladis.properties-sync, pending/,
   failure.json and verified.json under ~/.mladis-properties. A failed request
   retains the queued version. Throttling retries are bounded per call; unresolved
   jobs retry at the next timer. Compare expected HEADs, permissions, IDs and hashes
   before intervening. No force push, reset or deleting queued work. Reconcile
   via the command above with --reconcile; for recovery preserve config.json
   (owner-only path and ACL bindings), verified.json and pending/ together.
   To pause: bootout the owner LaunchAgent after it exits. For rollback disable
   the opt-in config after preserving the spool and revert only these sync
   commits, leaving all independent Git histories, Drive versions and DB intact.
   Never import older property snapshots into live reservations.

### Tests

Final suite: 99 passed (6 sync cases plus the same 93 cases above), no migration
drift. Browser writes used isolated fixtures. Synthetic rollback, missing access,
tampered pins, ambiguous upload, interrupted publish and duplicate replay covered.
Initial live job hit Drive quota; batch retained. Added read-before-retry for a
quota-limited copy and tested capped retry with simulated transport failures.

Local evidence: the retained first batch advanced the three children and
[parent 9ecdfc6](https://github.com/pzg8794/MLADIS-Properties/tree/9ecdfc6b6ede502eb3b2203125952422c7a39277)
without editing listing values. All three versioned snapshots and seven stable
Drive indexes passed hash/ID/ACL readback; earlier child bytes retained as
content-addressed backups. Git checkpoint stage bytes match Drive. An actual
local Django transaction saved each listing using name=F("name") and
update_fields=["name"] with unrelated Calendar and broad lake dispatch disabled
for that process only. The local save signal queued one batch; launchd runs
2 -> 3, exit 0, pending empty, identical projection and parent SHA. No listing
value or timestamp changed. This is not evidence of deployment or of a
production scheduler.
