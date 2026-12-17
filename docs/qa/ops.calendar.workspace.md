# Calendar Workspace Restoration

## December 17 | v20 Gmail payout notices

[Worker](https://github.com/pzg8794/MLADIS/commit/059d10bdb2d2b38e9de6f88c1fea133038b3d74c) |
[Source](https://github.com/pzg8794/MLADIS/commit/93f778e96f15c84e81e4151bb5fde7ed84cc0e5d) |
[Canonical local](https://github.com/pzg8794/MLADIS/commit/87bb45f6b73ae766d84af3746c93ea2306c32846) |
[Runbook](../admin-business-calendar.md#payout-notices-from-gmail-v20) |
[Restricted receipt](https://drive.google.com/file/d/1lxkRx1IByDj3K_qkmIyiola1Rc9Fpk2e/view)
SHA-256 23975ea81211ebcd85e1d7ca55e7458927c3f3002d9c2700114f5835873eb832, 3212 bytes, five named users.

Linux private notice-reader only; timer and grants unchanged. First 30 days
of payout subjects only: four real Workspace USD payouts, four unique
confirmation, listing, date and amount matches. One same Paid date; three
one or two days later. Repeated incremental run: unchanged digest. Paid
still 203 mapped owner entries, no new settlements. Calendar, Guests and
notices scheduled receipts at 12:42 / 12:44 / 12:46 UTC checked against
service invocations. No new money in scheduled run; initial live capture
was an operator start of the existing oneshot. Never added to totals.

124 tests each on macOS and Debian. System checks clean; no local migration
drift. Isolated Chromium controls, repeat load and bounds at 1440/834/390
with synthetic Gmail transport. Browser extraction separately checked on
three real email formats from the same mailbox. No new interactive OAuth.
Initial screenshots caught overlapping cells; final bounds and visual
checks passed. Fixture-only static root warning and navigation disconnects.
Mac binding first rejected due to private ancestry. Moved down to collected,
not a permission change. Verified first mirror and no-op replay. Owner
Django query-only render: four matches and configured Load from Gmail,
HTTP 200 private/no-store. Both local origins health and served JS/CSS
verified. Production site untouched, Stripe held. Keep v19 for confirmed Paid.

## December 17 | v19: owner catch-up and payout-source review

[Worker](https://github.com/pzg8794/MLADIS/commit/5faccb448d492ba2e29eec24da885bf320733833) |
[Source review and recovery](../admin-business-calendar.md#private-linux-paid-export-check-opscalendar) |
[Protected evidence](https://drive.google.com/file/d/1lUXU4XC0VIi-c9Rzkm-Cook13AlbsYmm/view) SHA-256 87104120dbfcaba6abb2c0d353a489401c15e0238b8392344a11f291c9b5220c, 4301 bytes.

Scheduled Gmail read 10:57 UTC: already_checked. Not a new Paid import.
The actual signed message had no USD control in either body and no attachment.
Isolated Linux replay: held until independently reviewed control supplied,
then staged, validated, projected and deduplicated. Private SSH pipe from a
prior owner checkpoint through --catch-up to canonical PaidHistory.advance
with SQLite query_only reproduced the existing owner ledger and Drive dates.
No publication, customer changes or provider connection.

Initial focused run: 20 pass, one wrong rejection path for a mismatched
owner checkpoint. Corrected before activation. Final 21 focused; 117/117
each on Mac and Debian, checks clean, no migration drift, fixture static
directory warning. New money and multiple missed days are synthetic only.
Separate worker validator and manifest updated, ten hashes and modes verified.
Owner-only publisher remains local. Automated report order and independent
control still require a supported upstream. No website deploy.

## December 17 | v18: private Linux Paid projection

[Worker](https://github.com/pzg8794/MLADIS/commit/0bbdac13fc5bb6ae7fdacc833e98f22b47ea7ad2) |
[Runbook](../admin-business-calendar.md#private-linux-paid-export-check-opscalendar) |
[Restricted receipt](https://drive.google.com/file/d/1Oi8y4M_ZQ5_-B1Sh8Zlo1aiP9pp-NPa2/view) SHA-256 c5a85feaefacbec59fbc8887b59508da3343bec9ac5c0e0aac7e1515ff98be1f, 4608 bytes.

115/115 on macOS and 115/115 on Debian, Django checks clean, no local migration drift.
Isolated static directory warning. Fixtures exercise delayed and invalid controls,
late second mail, altered and expired input, interruptions on both sides of
pointer advancement, cancellations and consecutive days including new transfers.

Separate Linux systemd replay at 10:41 UTC: actual signed report held without
control, staged after supplying the previously verified independent total, offline
validator reconstructed the owner-reviewed Calendar dates byte-for-byte from
the prior checkpoint. No added payout. Repeated mail skipped. Worker checkpoint
bound to matching Drive and local SHA. Both installed timers active and enabled,
ten hashes verified; manual start of the installed mail service at 10:42:20 UTC
returned already_checked. Not a new scheduled payout. Private test files removed.

No new grant, web release, database writes, owner ledger transfer or change to
notices. Still open: authorized recurring upstream source, independent control
delivery and owner publication while Mac is off. Worker dates are not web or
payment publication.

## December 17 | v17: host-requested export via Gmail

[Worker](https://github.com/pzg8794/MLADIS/commit/0516c69d867d6411f9994f4746db2fff3c6c4331) |
[Runbook](../admin-business-calendar.md#email-route-for-the-same-paid-check-opscalendar) |
[Restricted v17 evidence](https://drive.google.com/file/d/17EJGmQ7sX_VCmU-XX4RTZJV23YiRerfr/view) SHA-256 9c9973185cce43821eae17123dac97205b1ebc01e40e2366d61ee409d1e25176, 3533 bytes.

Actual host Paid > Send by email returned a 90-minute signed link, not an attachment. Eight scoped columns. Scheduled Linux 10:12 UTC verified sender, host and file hash against the v16 download (verified_replay); 10:17 already_checked. No second delta or earnings mutation. Canonical-local owner projection and Drive chain unchanged. Separate read-only Workspace credential; no browser state, site DB or changes to existing payments.

Five focused mail tests; 107/107 on macOS and Debian including new transfer through both workers, missing/wrong control, unexpected fields, redirect, forgery, stale and replay. Django checks, migration drift and systemd unit verification passed. Static directory warning in isolated tests. New cash flow fixture only. Manual host request and independent control, restricted publication still required. No production website deploy. See [Google demonstration](ops.guests.workspace.md).

## December 17 | v16: real Paid CSV and scheduled Linux validation

[Worker c19981b](https://github.com/pzg8794/MLADIS/commit/c19981bfdffb67bcc77d4513d097acd202185e0d) |
[Operator procedure](../admin-business-calendar.md#private-linux-paid-export-check-opscalendar) |
[Mailbox integration](ops.guests.workspace.md)

- Signed-in host, Paid, all dates, listings, methods and USD. Actual minimized eight-column download; no guest, reference or bank columns. No supported recurring CSV control found in Paid or Reports. No new PMS, browser session copy or scraping.
- Matched all transfers and detail spans, including repeats, two historical reviewed suffixes, and the outside listing. Six historical positions differ in order only. Matched full dashboard control independently of the file and all three prior anchors. No new transfer. Not proof of occupancy or verification of old per-line allocation.
- Tests: 6 focused isolated tests on macOS and 102 including focused on each of macOS and Debian (temporary static directory warning only); Django checks clean, local migration drift none. Linux unit verification passed. No production web release, site DB changes, Gmail changes, financial operations or Stripe.
- Unattended source and publication remain OPEN. The timer performs private validation only on fresh input. Empty inbox is not evidence of updated income. A signed-in host or approved source must deliver both current file and control. Keep device fallback; canonical local remains sole publisher. Only a separate reviewed handoff should enable automated publication with restricted Drive access.
- Google: branding verified, data access not verified, demonstration missing. Current public policy does not describe Gmail use, reviewer footage covers interactive access only. Protected receipt includes proposed scope explanation and server disclosure. Need accurate disclosures, reviewed retention/deletion, and consent-to-result demonstration for both paths before submission; no verification claim. [Google requirements](https://support.google.com/cloud/answer/13464321?hl=en) | [Demo](https://support.google.com/cloud/answer/13804565?hl=en).

[Restricted evidence and Google draft](https://drive.google.com/file/d/1fPLuqvV2VcOoDyczAI3VWxO-_E6uXnO0/view), 8888 bytes, SHA-256 ae17ef90ba6740f62a592aa48987233df5d15b1f97f7e50ec37b58c12a3ea5b2. Five named users, no broad grant. Scheduled Linux validation 09:30 UTC, matched own invocation and payload. Local dry run and apply 09:30 UTC, query-only DB, prior owner entries hash unchanged. New immutable dates and both Drive pointers verified. Local maintenance note: idle locks verified, device schedules not paused during manual refresh. Drive quota recovered before update; scratch path corrected to meet owner-only ancestry checks. Previous history retained.

## December 16 | v15: disputed cancellation resolved locally

[Protected receipt](https://drive.google.com/file/d/1f7SRwdGPZgMYVoePdozYJvgRs7gWkmAG/view) SHA-256 `48068c81d027bf2e8a9e2e8df091c77c4f51ce7de68d68f383a6f6f65309cd47`, 2860 bytes.

- Supersedes v14 pending status only. From the original Gmail confirmation, open the exact host reservation, Manage reservation > Print. The explicit cancellation matches the booking and payout notices by confirmation code and listing. The unrelated archive thread, conversation closure and overlap do not establish cancellation.
- Private trial then canonical local under paid.lock with SQLite query_only. Verified both previous heads, unchanged transfers, signed totals and supplemental dates. Version the matching statement classification before PaidHistory.commit; the pending label takes precedence until the ledger advances. Run prepare_airbnb_settlements and CalendarMirror.drain(False). Compare the full owner projection excluding its source hash, verify both later ranges and no added nights. No inference about occupancy before cancellation.
- PASS: zero pending; Calendar Analytics month and total checked in the local browser; matching line verified in [Payments](ops.payments.workspace.md). Remote dates, collected pointer and prepared output matched by hash, size and named access. Prior private versions retained. To reverse only against unchanged heads, under paid.lock restore the prior paid pointer first, then the prior review pointer from the receipt, regenerate and verify both projections. If new transfers exist, rebase only the classification on the new ledger. Manual evidence only; no scheduler, application, inventory or production changes.

## December 16 | v14: historical dates and cancellation evidence

[Canonical local](https://github.com/pzg8794/MLADIS/commit/8e7fa3034af63d8ac3d8fe9104dcd29209636d56) |
[Feature source](https://github.com/pzg8794/MLADIS/commit/4cf04cab8fad4dbb7cd8ab61c8fbed7d25f19f98) |
[Protected evidence](https://drive.google.com/file/d/171KahXj4d4Xrj0apgBsMs70SOqfkv1ZQ/view)
SHA-256 e039bc7c14904a246a424b70063e2a61b3dd102a819e01ac5c270362ecff2421, 3148 bytes.

- Compared the two truncated Paid transfers against their complete private reviewed parts. One also matched an original Gmail notice; no independent second notice for the other. Applied five positive reservation spans, not five new payouts. No change to cash, real reservations or availability. No customer or payout data copied to Git.
- Supersedes one v6 classification: the archived Airbnb cancellation is a different thread. The exact email-linked reservation and host detail support the payment but not cancellation or continuous occupancy. Two separately paid spans overlap. Keep that one range pending, not canceled or occupied. Require an exact reservation amendment or cancellation before resolving.
- Under paid.lock, verify prior head, private statement review and prefix, signed sums and listing/date scope. Key reviewed_spans by SHA-256 of the original encoded transfer. Move ambiguous spans from canceled to pending_review, preserving review provenance in the immutable prior ledger. Do not rewrite source transfers. Validate on private copy before PaidHistory.commit, prepare_airbnb_settlements and CalendarMirror.drain. Verify the immutable dates, both current.json hashes, original references and UI. The v14 receipt records this manual correction, not a scheduled invocation. Recovery: restore the previous verified pointer under paid.lock and mirror before reverting the scoped code; do not restore old bookings. See [runbook](../admin-business-calendar.md#paid-refresh-and-recovery-opscalendar).
- Feature Calendar tests 14 passed. Canonical snapshot suite: 76 passed and one conditional Guests browser case subsequently passed separately. Corrected isolated test import, synthetic OAuth fixture and temporary date comparison before applying. Local backup SQLite integrity OK. Isolated copy lacked live iCal binding; verified both signed-feed records on actual local. Read back Calendar Analytics and owner payout line notes. Drive source, prepared projection and receipt verified. Local only. No Stripe, provider transactions or production release.

## December 16 | v13: interrupted Paid delivery

[Candidate](https://github.com/pzg8794/MLADIS/commit/aeecc08354fd58a7c1f6fa30ee35946ef0f65d35) |
[Private receipt](https://drive.google.com/file/d/1zEjMGUcAjBfkwGpb_joZMKZ-F_YE9Rqh/view), 1524 bytes,
SHA-256 `f6e748f3cb33a5677ef2fed48ffa42b8e3c5127887392fe0b45a881d9649cfdb`.

Supersedes v11 manual recovery **only for scheduled work begun with this
revision**. Reproduced the stale-anchor failure after a successful head
swap but failed Drive projection. Under the existing lock, keep only the
prior ledger hash and input hash in owner-only collected/paid-inflight.json.
For identical input reconstruct the expected ledger with the prior three
anchors and total. Only the original or exact computed head is acceptable.
Finish missing projections, verify their hashes, write the receipt with
the successful invocation, then clear the marker. A changed file must
validate normally against the current head. Never advance on a stale
anchor, guess sent dates or substitute pending deposits for Paid data.

Systemd retries at 90 seconds with three starts per hour. On exhaustion
stop downstream imports, retain the marker and prior versions, and inspect
the input date, ledger and mirror status. No manual pointer rollback.
Retry with the same validated input that day or request a fresh anchored
export. Match the receipt to the successful invocation and verify Drive.

Mac and isolated Linux: 66/66 each (v11 labels plus bookings.test_guest_history).
The first Linux run lacked the Calendar Python library path and Guests
prepared dictionary (11 errors, one failure). Restoring those test inputs
was sufficient; same code passed. systemd-analyze verify passed. Provider
and Drive calls simulated. Not installed: the 23:05/23:15 UTC timers run
Calendar and comparison only, not Paid or Gmail. The v12 feed and private
runtime requirements still apply. No production financial writes.

## December 16 | Daily delivery and Linux readback

See [Guests v12](ops.guests.workspace.md) for the shared protected receipt;
no second copy. Matched the host's December Paid field to the owner-only
ledger using sent dates. Upcoming is not Paid. Verified the ledger head,
all-rows sum, sanitized history, collected reference, prepared SHA and
source digest, Drive readbacks and the actual Linux guest-history digest
chain. These verify the current snapshot, not fresh delivery.

Linux sidecar Calendar and comparison are active. The live app lacks
the scheduled Paid command, private ledger, incoming feed, Drive runtime
and full guest worker. The host's Settings and documents did not expose
daily reporting. The inspected tax summary is not a transaction file.
Require a supported source for the v11 contract; do not substitute
upcoming money, notifications, a browser session or a re-dated prior file.
The 64-test isolated Linux run covered valid import, stale anchors,
missing data, duplicate/replay, failed mirror, owner visibility and the
combined mail chain. No live financial writes or new timers enabled.

## December 16 - v12: Paid source and shared admin workflow

[Restricted receipt](https://drive.google.com/file/d/1hAAFvJmnbhIofxRKJ9WD5TGqRxwYgX-l/view), 984 bytes,
SHA-256 `27681b937a3151b1c832cb529282d392696d8b3fa1fc3c04dc210f7ca6e610b3`.

Read-only host check: Paid, all dates, all four listings and all payout
methods in USD matched the sum of 205 existing ledger rows. Three newest
sent dates and amounts matched. Not a new import or line-by-line audit.
Two targeted Workspace notices passed sender authentication and each
matched one reference and amount. Notice dates preceded Paid by one or
two days. Never assign sent dates from Gmail or compare the all-account
dashboard header to a three-product filtered total.

The [Airbnb export controls](https://www.airbnb.com/help/article/3632)
inspected support PDF reports and manual Paid CSV. No scheduled delivery
of the required daily Paid controls was available there. Preserve the
existing ledger, pinned date and fallback until an approved source
supplies the input below. No browser-session transfer to the VM.

Admin readback: Settings > Providers & Access is not a Paid connector.
Use shared listing IDs and a single Calendar pull for inventory and
Reservations, then [Guests](ops.guests.workspace.md) for reviewed links.
Calendar > Analytics consumes sent-date earnings, not projected payouts
from reservation ingestion. Reports measures requests; Command Center
shows queues and performance. Do not count these again as revenue or
mix them with direct payments and deposits.

## December 16 - v11: daily Paid input for Calendar Analytics, not live

[Restricted evidence](https://drive.google.com/file/d/1kIMkZMU1Aso-QJSLxTJAQi8M1R4VNRzY/view), 1803 bytes, SHA-256 `97c12f45c1b4a7c48dd4e6bcde618b06f38ed0662b262df70b9476d93c1ed68a`.

[de23af7](https://github.com/pzg8794/MLADIS/commit/de23af71de2614345e22703d81f82a14c78f01e4) extends the existing command, not the booking or payment models.
The current admin surface is Calendar > Analytics. Reports shows demand; Update
calendars pulls inventory. Neither proves a payout. Use actual owner-visible
transfers by sent date, not stay price, bank estimates or booking emails.
The local December view had two Paid and two Reserved stays. This was a
readback of existing data, not an automatic server receipt.

Proposed 07:15 New York job: the authoritative source must atomically deliver
one owner-only incoming/paid-YYYY-MM-DD.json under MLADIS_CALENDAR_ROOT
(.mladis-calendar in the unit). Use the existing [delta format](../admin-business-calendar.md#paid-refresh-and-recovery-ops-calendar):
as_of today, integer usd_cents for all dates and listings, newest-first
rows through the last three anchor rows. Use only the approved source.
No automated producer is connected. Do not change an old file's date.
The service takes the release lock, checks release and SQLite, uses query_only,
then runs refresh_calendar_paid --scheduled --apply. It advances the same
owner ledger and verifies the sanitized mirror chain. Check paid-refresh.json
invocation and input digest against the run and independently read back Drive.
On failure hold Guests. If a pointer swap succeeded, obtain a new prefix
from the current anchor before retrying. Never roll back unrelated data.

11 Paid checks and 58 combined checks (including Paid) passed locally; 58
combined passed on Linux with disposable DB and provider substitutes at
[34a27c9](https://github.com/pzg8794/MLADIS/commit/34a27c93bea1a3397876e0d7625d0777b655b6ed). Unit verification passed, no activation.
Requires approved upstream Paid feed, private ledger handoff, compatible
runtime and server-authorized restricted mirror. Keep the existing device
source until actual scheduled readback; see [Guests](ops.guests.workspace.md).

## December 16 - v10: Linux timer, inventory and reservation reconciliation

[Worker 1767d2c](https://github.com/pzg8794/MLADIS/commit/1767d2c1299f238f89aec2b966758ad7ce031ec5) |
[Protected verification](https://drive.google.com/file/d/1gDbC4nca6Ob47uScNzaG5LODBbTAuEqP/view)
SHA-256 c16498691cf1aa94576d6008c27ede0b5721edcfc559ae1c312e21cc5a71ea78, 3185 bytes. [Operations](../admin-business-calendar.md#linux-automatic-inventory-and-reservation-reconciliation).

VM release 2026.12.12-3 unchanged. Verified private pre-write runtime backup,
three real feed bindings, isolated DB replay twice, availability integrity
and systemd validation. At 21:05 UTC the persistent hourly timer ran the
feed-only version. The paired worker passed a systemd start at 21:08 and
a transient systemd timer at 21:09 UTC. Transient units and staging removed.
The added 07:42 Eastern schedule is loaded; its first daily occurrence is
not yet witnessed. Nine distinct ranges, all nine denied by availability,
two explicit reservations matched to reviewed references. Zero corresponding
server guest links. No unconditional conversion of blocked dates into stays.

Initial 48 checks passed. Expanded suite: the test booking was correctly
rejected when created after the block. Set up the direct booking before the
new feed instead. Final 50 passed (test_calendar_sync, test_calendar_paid,
test_guest_linux, test_guest_refresh, test_ops_guest_workspace.GuestWorkspaceTests).
No new web release, mailbox scan, payout import, Stripe or guest writes.

## December 16 - v9: Calendar and Reservations scrolling

[Local candidate](https://github.com/pzg8794/MLADIS/commit/f52f0a621038254c07db6475d391abf0b782bbe7) |
[Shared restricted verification](https://drive.google.com/file/d/1-a-NIh_Rp421k9hVIoenKRp9TwXfhjJ1/view)
SHA-256 44b550e33dd6a44adf869bdab8f5771b79b6f5450c9e32327bc9892c31532d6f, 1913 bytes.

Rebuilt Django assets, verified private backups before each local activation,
served asset hashes, health and unchanged owner diff. In frontend run
`node --experimental-transform-types --test tests/calendar-domain.test.cjs tests/calendar-layout.test.cjs tests/reservations-layout.test.cjs tests/reservations-domain.test.mjs`: 32 passed. Strip-only mode was insufficient for
the reservation domain; use transform mode. No production or data change.

Signed-in local browser: 1440x900, 834x1112, 739x882, 390x844, 320x680,
1280x620 and back. All six views fit the document without page overflow.
December Month/Week/Day: 35/7/1 dates for three stays. On phone the End key
reached List, Analytics and Nights endpoints with zero window scroll. Short
panes can scroll inside the workspace to expose the inner panel. Original
List tab retained its month and stay. See [Reservations](ops.reservations.workspace.md).
Prior sync verification and the v7 unattended follow-up are unchanged.

## December 16 - v8: Rooms and Nights

[Canonical local](https://github.com/pzg8794/MLADIS/commit/0d89e2add5664a3496a5339ca646edd4cbcce66c) |
[Restricted verification](https://drive.google.com/file/d/1vCBbsHrq5hFqvH6Niw90o-GpPXFwiKkV/view)
SHA-256 c70b5bd09a78175b0182beb9cf738d4040c1522119193fd9d9105b8167921f3b, 1327 bytes.

Calendar navigation only. Built the Django bundle, passed 24/24 Calendar
frontend tests and verified served assets, health and preserved owner changes.
March 2026, Rooms: resized the same tab from desktop to phone and back
(1440, 834, 739, 622, 390, 320 CSS px). No page or Nights horizontal overflow.
At 739x882 the page height fell from 1464 to 882. Later advanced the rows;
End reached March 31, disabled Later and left page scroll at zero. At 390px
G-102 reset the inner list to the start. Phones and short panes may still
scroll to reach the panel. Test viewport cleared and QA tab removed.
No data changes, production deployment or changes to v7 Paid follow-up.

## December 16 - v7: owner boundary and Paid end-to-end verification

[Local revision](https://github.com/pzg8794/MLADIS/commit/790e41a754a5de1b09f1d995d3063adaaeec335c) |
[Restricted record](https://drive.google.com/file/d/1b-Cg-pPKnCoHlQCUNHcbsw5w2JKcgmD1/view)
SHA-256 53018c703af2babf184f6be471c7d665122a235e33047e75d9a1a256a752cd7e, 3204 bytes.

Viber accepted v6 reconciliation, filters and checkpoint logic at source
level, but correctly returned the owner-only claim. Superuser alone included
the agent administrator. No disclosure was established. The v7 Calendar API
requires active staff superuser, configured owner username and verified
configured owner email. Tested other superusers, partial matches, unverified
email and staff: no payouts; counts retained. Owner sees amounts locally.

- Django Calendar 61 passed; bookings 500 passed / 5 skipped. Check clean,
  no migration drift. Local backup verified, owner edits preserved, unchanged
  JS/CSS matched. Hourly iCal resumed normally. No production or Stripe.
- Isolated in-memory replay advanced by two historical transfers to identical
  ledger, then repeated unchanged and recovered a damaged prepared file.
  Network denied; replay used a disposable mirror, never real inventory.
- Real signed-in Paid checkpoint and USD control matched. Manual validation
  and apply unchanged; no new transfer. Ran the real Calendar mirror and
  verified private source and both current files by Drive SHA-256, bytes
  and named grants. No amounts in shared projections.
- Browser traversed every month Apr 2022 to Dec 2026 via Previous period.
  Compared ordered month, paid, reserved, direct and sent cents by rolling
  check per year and overall; annual totals matched. Includes months with
  no arrivals. No console errors. No guest data captured.
- First unattended 07:15 check still pending at handoff. This supersedes
  the v6 privacy statement, not its separate single-stay evidence limitation.
  See [run and maintenance checks](../admin-business-calendar.md#paid-refresh-and-recovery-opscalendar).

## December 16 - v6: ops.calendar paid and filter reconciliation

[Local implementation](https://github.com/pzg8794/MLADIS/commit/2aaf8b241daf555eb826aeeb7047e74d5ff59f6c) |
[Restricted receipt](https://drive.google.com/file/d/14YPBiNdnXwh31yivb_2Cy5td57Uo5PcL/view)
SHA-256 b4ab284002945898fec72a31cf9b31d01553f6907fcb1d654a285f4080e91d37, 4150 bytes.
[Refresh and recovery](../admin-business-calendar.md#paid-refresh-and-recovery-opscalendar).

- CHECK: compared disputed Paid ranges to archived Airbnb Messages and the
  original host Gmail. One short stay relied on dated email correspondence
  and Paid, not an independently located archived thread. No remaining
  conflicting spans at capture. Not proof of check-in. No guest text in Git.
- TEST: new fixture initially included seeded listings; isolated the test.
  Final Django Calendar 59 passed, bookings 498 passed / 5 skipped. Check
  clean, no migration drift. Calendar frontend 22 passed; Django bundle built
  (existing Vite size and stay-6br warnings). Owner-only projection, controls,
  checksum failure, stale/duplicate data and no-change replay covered.
- LOCAL: verified private backup, applied scoped checkout with unchanged
  owner diff and modes. JS 0347745d36967dae4dfcff13729cbb53060cec138c33b17cb64a99f8f0f2abfc,
  CSS unchanged. Local and tunnel health passed; hourly job resumed exit 0.
  In Codex, compared May/June/July 2022 and December 2026 to Paid by sent
  date. Both quick rows selected one property; G-101 to G-102, combined
  and All reset worked at 1440/834/391 CSS px. No page overflow or console
  errors. Filter drawer retains multiple selection.
- SYNC: all-dates total balanced. Read three newest details again; dry run
  validated and apply unchanged. Verified three restricted Drive hashes and
  access. Device schedule active, first unattended tick not observed. No
  production changes, guest contact, financial operations or Stripe work.

## December 16 - v5: Analytics reconciliation

CHECK: The existing availability projection has no channel status or past stays.
Reconcile host Paid detail by listing and exclusive date pair, not payout count.
Keep inquiry threads, cancellation notices, unidentified snapshots and collisions
out of totals. Separate read-only channel evidence from inventory and receipts.
Use only signed blocks explicitly classified Reserved for current iCal bookings.

**Canonical local verified.** [Reconciliation](https://github.com/pzg8794/MLADIS/commit/85f90aac7a022bd9c4452ca5f5011d26855cd454),
[chart and listing totals](https://github.com/pzg8794/MLADIS/commit/74e387fc91977613c0604c30626ee2b3a517e430).
[Private receipt](https://drive.google.com/file/d/1eTGOHxk7IFSKISzXKZ4-vyQOOGuT5FGw/view)
SHA-256 b05a8aab65feafdfca3377441420bbc0d7aefb5007e6cb4a1cb8539ff8ebef47, 2965 bytes.
See [Calendar object](../architecture/booking-neuron/ops.calendar/index.json)
and [recovery guide](../admin-business-calendar.md). No production change or Stripe.

| Verification | Actual result |
|---|---|
| Source check | Airbnb Messages and owner Gmail search yielded leads, not final settlement evidence. CSV not returned to browser; reconciled all visible Paid rows and expanded stay lines instead. Row total matched account display including non-target listing. Private extract transcription length and rolling check matched; Drive hash and size read back. |
| Reconciliation | Duplicate ranges collapse; ambiguous combined/single overlaps withheld. Unmatched guest records and unidentified snapshots excluded. Paid is not proof of occupancy. No financial or guest record was created. Actual counts in restricted receipt only. |
| Tests | 53 focused Django passes; bookings 497 run, 492 passed, 5 skipped. System check and migration drift clean. 19 frontend passes, then 20 after adding the chart guard. Both Django bundle builds passed with existing asset/chunk warnings. |
| Browser correction | First render had correct values but fixed donut colors/stops and misleading zeroes on filtered-out buttons. Removed later fixed CSS paint, verified computed proportions for all listings, single listing and week, retained other listings' totals. |
| Actual local | Checked earliest month, mixed direct and paid month, cross-month arrivals vs overlaps, combined-only, week and month. Refresh via all three exports did not duplicate. No browser errors observed. Widths 1440/1182/1025/834/766/621/480/391/361, no page overflow; monthly chart scrolls internally. |
| Recovery & delivery | Verified private backup before both local changes. Checkout diff unchanged, launchd refresh returned 0, served bundle hashes verified. Prepared and collected hashes read back from restricted Drive. Receipt upload hit rclone quota twice; verified absent, completed using existing Drive connector. No duplicate or permission change. |
| Limit | Hourly refresh is for current inventory; update the private paid snapshot separately. Booking coverage can be incomplete. No confirmed occupancy or revenue inferred. |

## December 16 - v4: Calendar controls and resizing

**Canonical local verified**: [controls](https://github.com/pzg8794/MLADIS/commit/eb48a779e8301a20ee10a0b972ed78f088131f3c) followed by
[chart correction](https://github.com/pzg8794/MLADIS/commit/f139315f1db606ce3e5893f43f3c85391fd6a5c9).
[Operator guide](../admin-business-calendar.md) and [restricted verification receipt](https://drive.google.com/file/d/1VcqAjvkZD1jize_sAA5Q9Ywf2sac5rrI/view)
(202d972f3b1eab1b34ee7dc42a740dfe85fd8237bd31abf3ac6333e661dbe1dc, 2111 bytes; read back owner + four named writers).
No production deployment. Stripe HOLD.

| Check | Observed |
|---|---|
| Calendar / List View / Rooms / Analytics | No page-width overflow at measured 1440, 1182, 1025, 834, 766, 621, 480, 391 and 361 CSS pixels in Codex. Mobile target 390 rounded to 389/391 by browser scaling. Scroll inside the date strip and long charts only. |
| Periods, room totals, stay chips, filters, search, reset and drawer controls | Previous/Today/Next; Month/Week/Day; 14 week cells for two properties vs 21 for all; clear, empty-state reset, Escape, weekday counts and settings persistence. |
| List / Rooms | Typed search, all event kinds and time filters, stay selection, date expand, record opens Day, synthetic booking opens actual Reservations detail; correct selected stay carried to New Booking. |
| Analytics final retest | 1, 7 and 31 columns for Day, Week and December. Mobile weekly chart scroll width = client width = 332. |
| Canonical operations | G-101/G-102/G-All $50/$50/$100. Replacement Cancel (no secret entered), single refresh and Update calendars 7/0/2 ranges at 03:15 ET. Hourly job resumed, exit 0. No console errors observed. |
| Isolated mutation coverage | Manual block/price saves and removals, invalid feed rejection and reservation entry prefill on disposable SQLite. No real booking, deletion, link replacement, forced outage or guest message. |
| Recovery | Verified private captures 081259Z and 081458Z, mode-preserving allowlisted local source/index updates, untracked/staged edits verified. Pause idle refresh first, compare current files and owner edits against the saved checkout metadata, reverse the chart then controls delta if needed; never overwrite newer inventory. Recheck served hashes and origin/tunnel health, resume and verify the job. |

Reproduce frontend: from frontend run `node --test tests/calendar-domain.test.cjs tests/calendar-layout.test.cjs`
(18/18 final) and `npm run build:django`. Backend: in an isolated Django test
environment run `test bookings.test_calendar_sync bookings.test_calendar_workspace bookings.tests.BookingCalendarServiceTests bookings.tests.BookableItemCalendarAdminTests bookings.tests.CalendarOpsTests` then `test bookings`. Keep feed URLs out
of logs and use only synthetic records for writes. No new data model, no
training and no duplicate lake. Stage indexes retain previous data references.

### Change and retest log

Object: ops.calendar (navigation, blocks, nightly overrides). Local only.
Clean Calendar branch at 72c014e; serving base 29b00f9; preserve owner edits.
Scope: Calendar views/domain, responsive CSS, generated bundle, focused tests,
existing records. No auth, payment, reservation mutations or production.
Gate: isolated controls and API tests, canonical readback at varied pane sizes,
stop on state drift. Pre-change Codex pane: Analytics clipped (409px content
in 380px), midwidth navigation clipped (379px in 218px), New Booking offered
only G-101 with all three visible. Check view and date retention, hidden
weekends, filter consistency, overlays and mutation feedback as part of QA.

Backend preflight: 50 focused Calendar cases passed; 494 bookings cases
ran (489 passed, 5 skipped; system check clean). Isolated SQLite, outbound
network denied. No backend, schema or scheduler change required by these tests.

Controller: persist date/view/repeated item IDs/weekend preference only;
no guest search strings. Keep explicit Day visible on weekends. Filter
checkboxes remove one from All; chips can isolate one. Use the active room
as the default in New Booking, retain visible choices, and open List records
in Calendar Day details, not the raw admin. A range outside the loaded
snapshot must not report a definitive absence of records.

Presentation: allow the toolbar to reflow at the pane width. Keep actions
visible, property labels pinned, and the selected date centered on resize.
Scroll wide date/chart content locally. Record Mix now renders the same
reservation/block/override counts as its legend (previous gradient was fixed).
First Django build succeeded with existing static stay image and chunk notices.

First browser pass: separate Django SQLite and cookies, synthetic manager,
no outbound network. Created/removed a block and $112.25 price; three-night
prefill reached New reservation with payment, hold and notification untouched.
All List type/time options, stay filter, expansion, selected record and Manage
stays route exercised. Found label/notes carrying from block to rate, Rooms
setup requiring horizontal scrolling, wrapped unit labels and a missed click
during rail expansion (keyboard worked). Isolate drafts by property/action,
wrap setup, align whole nights and anchor rail controls to the right edge.

Retest: drafts remain independent; 5 selected stays x 5 weekdays persisted
between Rooms and Calendar. Day explicitly showed Saturday for all 5.
Missed click reproduced on desktop again: button bottom 864 at height 840,
page scrolled 36px on click. Reserve the intrinsic command bar height instead
of assuming 24px. Retest first click from page top before local activation.

Retest passed: at desktop 1440x840 the bottom of New Booking was 828px,
page height 840, scrollY stayed 0; first click opened the modal. Repeated
save/remove on a manual block and price ($51.50), notification dismissal,
Settings checkbox, operational Settings route and invalid feed rejection.
Rooms setup fit 319/389/619/766/834/951/1180/1270/1440 CSS px; 319px had
one pixel of page rounding. No provider calls in fixture. 17/17 Node cases
passed; build:django passed. No test account added to canonical data.

Canonical checkpoint eb48a77: backup verified and owner diff preserved.
G-101 refresh returned 7 unavailable ranges; selector listed all three
stays; Day tabs handed off distinct IDs with $50/$50/$100. Calendar,
expanded List, Rooms and Analytics passed page-width checks. Mobile Week
Analytics had **7 bars in 31 tracks** due to a later fixed CSS override.
Removed that override and added a breakpoint regression test before closeout.

## December 16 - v3: real Airbnb feeds and hourly local update

Supersedes the v2 missing-link status. [Code](https://github.com/pzg8794/MLADIS/commit/29b00f9b8f1175dd81877ed4a7de8aa6b9cef934)
and [operations](../admin-business-calendar.md). Protected [v3 receipt](https://drive.google.com/file/d/1o2PtZ86ALk29yjYmwqaKpbtniHWGB5Dc/view)
09552a42544256c5bb7ce701fbaa4141c6d9fb3d8ae483df5c2e2431842113ea
(2302 bytes; owner and four named writers). No feed links in Git or Drive records.

- Actual host page IDs matched all three stays; fourth listing excluded.
  Older URL validator missed token-only exports. First two local attempts
  crashed the forked process before committing. Disabling ambient proxy use
  alone was insufficient. Darwin getaddrinfo crash resolved by isolated exec
  with private stdin. Existing block identity, permissions and CSRF retained.
- Codex pane: connected each export and clicked Update calendars. Each
  imported timestamp advanced. Independent iCal reread matched all active
  local ranges including the empty feed; a combined closure blocked both
  apartments. These are unavailability signals, not confirmed revenue.
  Google Calendar: three named subscriptions still checked after navigating
  back to the Agent's week. Current-week events visible for populated feeds.
- Local launchd RunAtLoad exited 0 on all three; 3600-second interval read
  back. Timestamps advanced with identical IDs, ranges and update times.
  Initial run verified, not a guarantee of future uptime. No reverse sync.
  Collected and prepared Drive hashes matched. Mined references unchanged.
- 50 focused Django tests and 15 frontend tests passed; build:django passed
  with existing stay-6br and chunk warnings. Week grid: 21 cells at measured
  1439/834/390 CSS pixels; no document or cell overflow. Improved price
  hierarchy, today marker and distinct closed nights. Both local health
  paths and served JS/CSS verified. Prior owner changes preserved; private
  receipts retained. No production change, migration or Stripe activity.

## December 16 - rates, Airbnb and Drive, v2 (canonical local)

Supersedes the unconfigured rates and mirror status below. [Runbook](../admin-business-calendar.md)
and [object](../architecture/booking-neuron/ops.calendar/index.json).
Implementation [0c2ac12](https://github.com/pzg8794/MLADIS/commit/0c2ac1204bb7218a365a4f069da9328a6fec5166)
plus [ee53327](https://github.com/pzg8794/MLADIS/commit/ee5332738b526f43946d7d4a1992ef81269d972b) for one-click Update calendars.
No production, Stripe, migration, historical server or checkout price changes.

- Backup before activation: existing archive verifier, SQLite quick_check and
  receipt recheck passed. Restricted [receipt](https://drive.google.com/file/d/1fcwzPklOwmh9BAqh45nvgyQ9aYvtAprb/view)
  SHA-256 f57f8bc4fe39a43b39cb786df2921a514d73e75dc347efd6abc34a3f2f1e74bb,
  2164 bytes, owner and four named writers. Private local recovery directory
  under ~/.mladis-private-backups identified in receipt; includes before.env,
  checkout.json, runtime archive and verification receipt. Never publish it.
- Port 8000: exact 26-path delta including prior v1 docs from ffb00ef.
  LocalCheckout checked index, prior bytes and owner changes, preserved
  existing modes, staged edits and untracked state. Runtime-only launcher
  reused the tunnel. Both health checks passed; served JS/CSS hashes matched
  the committed assets in the receipt. Historical 8001 workers untouched.
- Isolated Django 47 focused passed. First broader runs exposed sandbox
  runtime_datastore write denial and missing static manifest. Used temporary
  data directory and collectstatic in scratch; final bookings run 491 total,
  486 passed, 5 skipped, 0 failures. System checks clean; no migration drift.
  Frontend calendar domain/layout 15 passed; build:django passed (existing
  stay-6br and chunk size warnings). Run bookings.test_calendar_sync plus
  bookings.test_calendar_workspace and the calendar tests in bookings.tests.
- Existing signed-in Codex pane: 1440/834/390 week grid and settings, 21
  cells, no document overflow. G-101/G-102/G-All $50/$50/$100 defaults.
  Update calendars opened three disconnected controls. Invalid non-Airbnb
  URL rejected. No stored export links; live retrieval NOT TESTED.
  Synthetic tests: scoped URL/redirect, malformed calendars, CSRF, permissions,
  stale update, idempotent refresh/removal, manual preservation, exclusive
  checkout, shared inventory, privacy, skip unchanged and rollback suppression.
  Batch test: one failure did not prevent another update, duplicate and
  disconnected entries skipped.
- Mirror: forced initial upload, then genuine local one-night G-101 override
  on an empty 2027-06-23. Observed changed protected prepared SHA-256 before
  deleting only that override. No repeat command needed. Verified zero test
  rows, restored base rate, initial fingerprint, both Drive IDs/bytes/hashes,
  one owner and four named writers, sent state and no pending work. Drive
  quota errors on readback resolved with bounded retries. 1,095 nightly
  rows across three products, not independent inventory. See v2 receipt.
  Next: link actual Airbnb exports privately, compare dates and refresh twice.

## December 16, 2026 - canonical local PASS, production NOT TESTED

Supersedes the local HOLD below for this incident only. [Calendar index](../architecture/booking-neuron/ops.calendar/index.json)
and [restricted verification receipt](https://drive.google.com/file/d/1t_ffk3Wf38nz0YFYI1ejLxOpRni6DSgp/view?usp=drivesdk) link the same three ledger IDs.
Receipt SHA-256: `f962aadc946eebdfbb0508dc86abf89281e1200589bdc8ca73c39633d82e0cfe` (4558 bytes).

- Root cause: after worker replacement the deployed model expected reviewed_quote;
  the local SQLite database was still at 0033. Health alone masked a calendar API 500.
  Earlier shared-writer assessment corrected: the old checkout's default symlink
  exists but running 8001 uses legacy_settings and separate synthetic 0027.
  Observed historical response header, health and unchanged worker pair.
- Viber accepted a single-owner local exception only. The initial and post-drain
  SQLite Backup API archives passed the existing private verifier. A private copy
  received only 0034. Compared previous columns across 55 tables including sessions;
  FK and integrity checks passed. No destructive reset, migration of original
  bytes or owner edit replacement. Source and index transition limited to the
  exact 22-path direct child [ffb00ef](https://github.com/pzg8794/MLADIS/commit/ffb00efde7221329350a3297f1c090eb53bc9113).
- Tested same-volume swap and reverse before draining. Paused local tunnel ingress,
  stopped 8000 gracefully, rechecked fingerprints and no observed open handles or
  sidecars. Exchanged closed files atomically, retained the original inode in
  private recovery storage and verified both identities. No admin authority or
  kernel writer exclusion claimed. Keep 0034 after new writes; never swap a
  stale backup over them. No tag or change to the prior release marker.
- A first isolated check lacked a static manifest. Actual local configuration
  and isolated collectstatic/read-only retry passed. Canonical write-denied readiness
  passed. Runtime-only launcher skipped setup. Served JS/CSS matched the pinned
  bundle. The first tunnel probe failed; repeat contract and HTTPS 200 passed.
- 14/14 isolated calendar API tests passed. Actual signed-in pane: API 200,
  Calendar, List View, Rooms and Analytics opened. 1440 month G-101, 834 week
  G-102, 390 day combined: no document overflow, selection and next-day checkout
  links correct. Mobile opened the prefilled reservation form without submission.
- Local synthetic G-101 block 201: G-101 and combined blocked, G-102 available.
  Remove 200. Price override 201: G-101 only. Remove 200. UI restored and DB
  checked for zero remaining test rows. No provider, payment or production test.
- Default prices are absent locally. Do not infer zero. Drive collection metadata
  is historical; prepared data is a December local snapshot, not a live replica.

## Local activation follow-up - December 15, 2026

The owner expressly authorized backup and canonical-local activation; no
additional generic owner GO is needed. Application remains exact `ffb00ef`.
Existing tooling was extended narrowly at
[`76984325dfe1a47b4b25be2f444ae07c41282a0f`](https://github.com/pzg8794/MLADIS/blob/76984325dfe1a47b4b25be2f444ae07c41282a0f/docs/qa/ops.release.code_only.md#december-15---exact-calendar-profile-compatibility-native-authority-absent)
to accept the exact calendar source, while retaining the original32673 profile,
private-readiness boundary, backup, identity, native-control and recovery gates.
24 distinct isolated cases passed (23-case wrapper178.598s plus final3-case
focused33.492s, two repeated). Actual calendar controller interruption/recovery
preserved newer synthetic data. Independent source review found no material
issue; execution remains worker-attested, not Viber acceptance.

Actual starting HEAD remains `e19ed84`, worker7733/61586 and serving marker
`release/2026.12.12-3` unchanged. A new authorized private online backup
`mladis-runtime-20261216T042308Z.tar.gz` is270742bytes, SHA256
`1006b879bf3053a59502473982e8c8f06f1006fe4f8ff01e7fa490dbea84bb4f`.
Extracted integrity_check passed, schema0033 and absent reviewed_quote confirmed.
Owner/staged/untracked recovery and byte-equal private configuration/identity
were retained0700/0600. Raw backup stays outside shared QA. This is not a fenced
maintenance receipt. Existing owner fingerprint and all checked600 modes match.

**Actual activation remains BLOCKED, not completed.** The existing native
adapter supplies only an abstract maintenance authority and same-UID disposable
fixture, not a real installed host controller. `sudo -n -l` requires a password.
No authority-backed storage/admission/runtime binding exists to inject into the
existing migration gate. A cooperative lock or stopping Gunicorn cannot be
silently promoted to the previously required native host exclusion.
No migrate, source staging, worker reload, account/ACL/storage change, release
tag, provider call or production contact occurred. Post-activation desktop,
tablet and mobile tests were not possible and are not claimed from prior
isolated screenshots. Both local health URLs remained healthy.

Viber receives the exact missing native-administrator binding decision, rather
than another application rewrite or generalized infrastructure prototype.

Classification: RESTORATION / DEFECT CORRECTION. Date: 2026-12-15.
Existing feature identities: `ops.calendar.navigation`, `ops.calendar.block`,
`ops.calendar.price_override`. Branch: `codex/calendar-operational-20261215`.
Starting revision: `098d7166d5598299673a0264e253c4ea8b33576c`.

## Scope and Architecture

The owner authorized reuse of the existing calendar worktree and preservation of
all canonical owner edits. The object is the existing booking calendar, including
its handoff to the existing reservation form. No new booking model, schema,
authentication mechanism, payment flow, or release framework was introduced.
`BookingCalendarService` reuses the physical-inventory service. Controllers
validate/authorize mutations and return authoritative state. Frontend domain
projections own presentation calculations; React renders them.

Changes repair the bounded responsive grid, keyboard/touch controls, async retry
and stale-response handling, actual block/price forms, permission enforcement,
physical-unit projections, selected-room status, unique counts, and civil dates.
New Booking now preserves property/dates into the existing request form instead
of creating an AvailabilityBlock. Fake hourly availability and non-saving settings
were removed. Feed configuration is not presented as verified synchronization.

## Execution and Results

| Check | Actual result |
| --- | --- |
| Backend focused calendar/reservation slice | 55 passed (26 new calendar workspace tests + 29 existing) |
| Complete bookings suite, final run | 484 discovered; 479 passed, 5 existing opt-in browser skips; 0 failures/errors; 11.388 s |
| Frontend domain/layout regressions | 14 passed, 0 skipped |
| Django system check | PASS |
| Migration drift | No changes detected; no calendar migration added |
| `npm run build:django` | PASS; existing non-breaking `stay-6br.jpg` and chunk-size warnings retained |
| Actual isolated Django browser at 1440 / 834 / 390 | PASS: populated grid, no document overflow, stable controls, no console errors |
| Month / Week / Day | PASS: 126 / 21 / 3 cells for the synthetic January 2038 fixture |
| New Booking handoff and actual form POST | PASS: selected G-102, Jan 14-15, NEW inquiry persisted |
| Synthetic inquiry financial state | 0 payment holds, 0 deposits, 0 invoices; no email sent |
| Block / nightly rate create and remove | PASS; combined row reflected the component block; test additions removed |
| Read-only staff | PASS: disabled controls and backend 403/CSRF regression coverage |
| List / Rooms | PASS: component records retained under combined filter; selected room's own night status |
| Analytics | Route/real-record rendering smoke only; not an independent audit of every analytics metric |

The five skipped tests are existing opt-in browser harnesses, not a claim that
browser testing was executed by that suite. Calendar browser execution was
performed separately in the Codex pane against the actual isolated Django app.
The fixture used synthetic records, local-only sockets, in-memory email, no
financial/agent keys, task-local SQLite/media/lake, and disabled Drive sync.
Three confirmed fixture bookings remained; the UI-created NEW inquiry did not
consume inventory. Its configured pricing snapshot is not a financial hold.

## Visual Evidence

Before is an actual canonical-local capture, cropped to exclude the owner header.
After images are actual isolated application captures with synthetic identities,
not mocks and not production deployment evidence.

### Before: mobile date stack

![Actual canonical calendar before layout correction](evidence/calendar-operational-2026-12-15/calendar-before-390.jpg)

### Full candidate: desktop, tablet, mobile

![Isolated calendar at 1440px](evidence/calendar-operational-2026-12-15/calendar-1440.jpg)
![Isolated calendar at 834px](evidence/calendar-operational-2026-12-15/calendar-834.jpg)
![Isolated calendar at 390px](evidence/calendar-operational-2026-12-15/calendar-390.jpg)

### Existing reservation form handoff

![Selected property and dates](evidence/calendar-operational-2026-12-15/calendar-handoff-390.jpg)
![Actual reservation form prefill](evidence/calendar-operational-2026-12-15/calendar-reservation-prefill-390.jpg)
![Created payment-free NEW inquiry](evidence/calendar-operational-2026-12-15/calendar-created-inquiry-390.jpg)

### Night-based room projection

![Selected G-102 night states](evidence/calendar-operational-2026-12-15/calendar-rooms-390.jpg)

## Actual Canonical Local Boundary

Only the CSS-only increment `e19ed844a9a997e73755dc3f5c3a8acc731ed1f3`
was fast-forwarded into the canonical checkout, using umask 077. Actual browser
checks at 1440, 834, and 390 showed bounded layout without document overflow and
no console errors. Backend and JS were not activated. The owner edit fingerprint
remained unchanged, and checked source/CSS/JS modes remained 0600.

The canonical worker still runs the existing backend against schema 0033 while
accepted pending booking work requires 0034. The pre-existing local migration and
recovery qualification gate was not bypassed. Therefore full functional-calendar
acceptance on the actual canonical site is **BLOCKED**, despite isolated PASS.
The serving release marker remains `release/2026.12.12-3` / `cb1b89e`.
No production inspection, activation, financial provider action, or Stripe work.

| Served artifact | SHA-256 |
| --- | --- |
| Actual canonical and candidate CSS | `3d01b4087775d4cf61ee26dcd2215c2c0afad3d4a3b34c93a43f2ea69a610359` |
| Functional candidate JS | `1e21f7daa0c857fad82c4fddc8845798eaca9cddab6e46d9418893f0c0d60895` |
| Actual canonical JS, unchanged | `8989cd68f0cfbc9f7a8434ead0fb9e11590bca1f6fd7a7e2c914f64a25cade8e` |

## Test Isolation Incident and Correction

An initial localhost fixture used default cookie names, causing the canonical
browser session to sign out because cookies are host-scoped across ports. The
fixture was stopped and assigned distinct QA session/CSRF cookie names. The owner
session was restored through normal Google sign-in using the existing identity,
then remained signed in across subsequent QA login/logout and read-only-role
checks. No authentication source, credentials, Workspace account, or business data
was changed. This session side effect is disclosed rather than omitted.

## Earliest Unfinished Gate

Independent candidate review and the already-open canonical-local migration/
recovery gate precede full backend/JS activation. Reuse that existing release
work; do not create another framework. Actual-local end-to-end confirmation and
separate production authorization remain unclaimed.
