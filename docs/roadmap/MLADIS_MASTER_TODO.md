# MLADIS Master TODO / Roadmap

Last status sweep: 2026-06-19

This is the central execution checklist for MLADIS. It consolidates the business/legal checklist, platform-account tracker, architecture roadmap, live-deployment notes, and current product/re-architecture priorities.

Sensitive values and official private records must stay in the private Google Drive business-record vault, not in GitHub.

## Website Operational Completion

### December 19 | ops.settings.workspace | Four restored sections
- [QA](https://github.com/pzg8794/MLADIS/blob/74618fe650b54400fee565f8bd8e29fb8e9b0193/docs/qa/ops.settings.workspace.md) 5bea69a3148d0b2f4c3585ffe351d2f22e2a3126 active locally. FairAgent, Knowledge Base, Roles & Access, Integrations. All 11 tabs checked in local pane; 47 Django/browser and 3 layout tests passed, including 1440/834/390. Protected Settings archive 5bea69a314-settings-sections.zip verified.
- Configuration only for providers; no external delivery or live privilege changes. Manual SMS and WhatsApp retained. See QA for remaining mock-only controls. No production deployment.

### December 19 | ops.settings.workspace.notifications | Manual SMS and WhatsApp
- [QA](https://github.com/pzg8794/MLADIS/blob/65d27683d3d14bf2675abddcc1244bc94a34051f/docs/qa/ops.settings.workspace.md) afd212580bf8c4b3bb7e85385b5eaa2e74f5bace active locally. Channel previews and per-staff office drafts. 32 tests passed including isolated Chromium at 1440/834/390.
- Saved and reloaded both manual switches on canonical local. Health 200 and served JS/CSS match. No automatic phone activation, real sends or production deployment.

### December 19 | ops.settings.workspace | Guest documents and providers
- [QA](https://github.com/pzg8794/MLADIS/blob/bc9db0c463578f4093e6f03b817d87508022bab2/docs/qa/ops.settings.workspace.md) f114788900946efc0b0cdb6f22808e733f7266c7 active locally. Provider configuration readout and versioned guest documents. 18 tests passed including isolated Chromium at 1440/834/390.
- Local health 200, served bundle matched. No live provider test, real terms changes or production deployment.

### December 19 | ops.guests.workspace | Local forward and archive verified
- [QA](https://github.com/pzg8794/MLADIS/blob/7dbb8a325db359753199a4b411e302d7a957ce5b/docs/qa/ops.guests.workspace.md) 827262b04d12d2324f887ae4549884c83804eacf: local read-only projection to sole Linux publisher, 10 tests and isolated changed-thread SSH replay passed. Mac-only changes require Mac connectivity.
- 170 remaining completed. 203 exact releases, 406 matching asset digests, five active groups, zero duplicates or pending. Three Drive backups verified. No production deployment.

### December 19 | ops.guests.workspace | Independent Linux publisher
- [QA](https://github.com/pzg8794/MLADIS/blob/de56099ab472f5c984409f9b94febb4dc5cf54e9/docs/qa/ops.guests.workspace.md) 1fc6697dbe17f006faa30ad36f4cca9b7a9d9d73: 6 worker tests passed. Five-minute Linux timer fired 10:00:01 UTC and published nine releases via Actions. Three protected Drive snapshots verified; all private child heads match parent d7e07eb.
- 33 historical releases verified, 170 queued, five active. Mac publisher retired. Linux processes its Gmail/Calendar register and transferred references, not future Mac-only edits. No production deployment or paid activation.

### December 19 | ops.guests.workspace | Linux backup and local sync activation
- [QA](https://github.com/pzg8794/MLADIS/blob/2543d8cfd1f08e690b5387080c449a608146fc1e/docs/qa/ops.guests.workspace.md) 41646d2f3f29d0273b51919b52ae591cde85836b: 30 tests, read-only Mac source + GitHub publisher, verified Linux Drive backup for all 208 listing groups. Six real releases verified; 197 awaiting archival. LaunchAgent kicked exit 0, elapsed tick not observed.
- No production or paid activation. Later: review Calendar, Deposits and Reports bindings for G101/G102/G0 and collected/prepared/mined version references without duplicating data.

### December 19 | ops.guests.workspace | Reservation history and customer sync
- [QA](https://github.com/pzg8794/MLADIS/blob/33b1fb9a065e9fe022267a1ce11633c0955f07ca/docs/qa/ops.guests.workspace.md) 4ed77d0b40a1e06888f0f3bd6900cd862f7c5811: 51/51 isolated tests, 1440/834/390, local Git with simulated release assets and Drive. No deployment, paid activation or customer publication.
- Standard for all scoped features: G101/G102/G0 + PascalCase (Customers, Reservations, etc.). Private parent e63034520b67fefca3ad8dfb5929ccfe65d5fc12 aliases verified. Next: independent review and protected worker binding.

### December 19 | ops.guests.workspace + ops.settings.workspace.notifications | Customer composition
- [Customers](https://github.com/pzg8794/MLADIS/blob/935e8df82898cb9ca59217d0739f093bbee94f9b/docs/qa/ops.guests.workspace.md) Owner standard: parent registry pins independently versioned children via Git submodules; concurrent active records coexist on main, named per-object releases retain history, protected Drive backs up verified versions. Reuse existing bindings before creating new ones. Customers fe23684e6e3fde57fc81937ee6669b53c2e282f5: 3 private pins, 2 archive tests. No sync or import yet.
- [QA](https://github.com/pzg8794/MLADIS/blob/935e8df82898cb9ca59217d0739f093bbee94f9b/docs/qa/ops.settings.workspace.md) Guest portal confirmation automation 13e5b816ccd7efd68627a95c31e5828808d55504 isolated only. 41/41 Django and browser tests (1440/834/390), simulated transport; no live activation or delivery.

### December 19 | ops.settings.workspace.notifications | Canonical guest handoffs
- [QA](https://github.com/pzg8794/MLADIS/blob/ec8381b8b89d6f6779d86a22cc69c4c3d82d6ece/docs/qa/ops.settings.workspace.md) Canonical local 021b07fd7a90d909ee989f3804a5a5c0eef53804: temporary guest tested in Codex. Both consent gates and recipient links PASS. WhatsApp web recipient PASS. SMS native launch blocked by browser policy; WhatsApp native launch unconfirmed.
- Copy UI reported success; clipboard paste unverified. Two prepared events, no sends. Removed fixture and two QA entries, 219 profiles before/after. No paid activation or deploy.

### December 19 | ops.settings.workspace.notifications | Canonical activation
- [QA](https://github.com/pzg8794/MLADIS/blob/a1957a8d19525dbc34bc7a0d8b6481acf139c39c/docs/qa/ops.settings.workspace.md) Canonical local 021b07fd7a90d909ee989f3804a5a5c0eef53804 activated from 341a4bae164e212fe0998175f98969ee88ca7af9. Signed-in Guests opened and reloaded. Health and served JS parity PASS.
- 32/32 isolated tests on canonical code including SMS and WhatsApp review, copy and link checks at 1440/834/390. No eligible unique international direct profile for live handoff. No delivery claim, paid activation or production change.

### December 19 | ops.settings.workspace.notifications | Custom guest handoff
- [QA](https://github.com/pzg8794/MLADIS/blob/c6af00c21866af7d2b6965bd307bbab5c946f438/docs/qa/ops.settings.workspace.md) Custom guest SMS and WhatsApp: staff-assisted preparation PASS in isolated Django. External app send and delivery NOT TESTED. Automated custom transport BLOCKED by trial template limits.
- 341a4bae164e212fe0998175f98969ee88ca7af9: 35/35 passed including Chromium 1440/834/390. No customer contacts, paid activation or deploy.

### December 19 | ops.settings.workspace.notifications | WhatsApp delivery closeout
- [QA](https://github.com/pzg8794/MLADIS/blob/dfbb07092a698ad9de3b5eb74c79389d5bcf09da/docs/qa/ops.settings.workspace.md) PASS: original local WhatsApp support trial message (08:08:46 UTC) advanced from sent to read. Console and local Trial.check_delivery agree; no provider error.
- Verifier a04ac22e3fc13a0487b4f7e670249f2aac766742, read-only check 08:15 UTC. No resend, code change, paid activation or deployment. Trial template only.

### December 19 | ops.settings.workspace.notifications | WhatsApp receipt
- [QA](https://github.com/pzg8794/MLADIS/blob/e53fd4312ba75fd6ba6946bb9490377879b1299e/docs/qa/ops.settings.workspace.md) WhatsApp pairing PASS. One local Django support template sent at 08:08:46 UTC; API and console SENT, no provider error. Handset delivery pending. Two earlier automatic replies excluded.
- Verifier a04ac22e3fc13a0487b4f7e670249f2aac766742: 13/13 operator alert tests passed. No resend, paid activation or deploy.

### December 19 | ops.settings.workspace.notifications | Local trial API
- [QA](https://github.com/pzg8794/MLADIS/blob/9bf9af28cd34d59ba4d378f199d9d6f6c858642c/docs/qa/ops.settings.workspace.md) Local Django to Twilio Trial SMS DELIVERED 08:05:06 UTC. WhatsApp join received (12300), automatic reply read; pairing screen still pending. MLADIS WhatsApp outbound NOT TESTED.
- Code eee3c0114e676d2f39ce83c1be43621f2a174b05; 12/12 isolated notification tests passed. No paid activation, guest sends or production changes.

### December 19 | ops.settings.workspace.notifications | Trial transport checkpoint
- [QA](https://github.com/pzg8794/MLADIS/blob/f196062c1e5cc1f569a262579e3d7ae458587465/docs/qa/ops.settings.workspace.md) Twilio sandbox logs: verified tester inbound Received, return Read. Connection screen still requests linking. Prior SMS Delivered via console only. Neither is proof of MLADIS-originated delivery.
- Local qualification command b13a6908e1b52c35bbfc7ff2461c8800ba5a2691; 12/12 isolated Django tests with simulated transports. Awaiting trial authentication and WhatsApp ContentSid. No paid activation, worker change or production deploy.

### December 19 | ops.settings.workspace.notifications | Twilio limited trial
- [QA](https://github.com/pzg8794/MLADIS/blob/511fc5f3bd522456f926e49ae1589f92e0c3af8c/docs/qa/ops.settings.workspace.md) Twilio Limited trial: one SMS support sample to the verified business tester, console log Delivered (100 to 99 units). WhatsApp awaiting device opt-in. No paid activation or production deployment.
- 11/11 isolated Django operator-alert tests passed with simulated transports. Local health OK, paid worker flag off. Console sample is not MLADIS-to-handset verification.

### December 18 | ops.settings.workspace | Phone delivery qualification
- [QA](https://github.com/pzg8794/MLADIS/blob/c725ed78035a150a9102ea3b079ab3ff06203f6c/docs/qa/ops.settings.workspace.md) | source ec5cec4e2d09dd9d4680890e83f60ce4e2d4dc5c | local 43faa9405d9e9dd806ceaf7a23966376850a7509.
- ops.settings.workspace.notifications: automated SMS and real WhatsApp delivery BLOCKED. Local opt-in WhatsApp STATUS replies only; no unsolicited sends. No Meta account changes, customer messages or paid services.
- 76/76 local Django + Chromium at 1440/834/390; 35/35 frontend. Signed webhook, duplicate, expiry and delivery state simulations only; no real phone delivery. Local health, JS/CSS parity and migration drift passed. No production deployment.

### December 18 | ops.settings.workspace | Staff notification routing
- [QA](https://github.com/pzg8794/MLADIS/blob/d21e14cf7a4e6acf84a90d38db34551c074a756c/docs/qa/ops.settings.workspace.md) | source f4493cf00613f10673f26f82e500246e2692cbf4 | local 4062faf461c4a4adfe415618c87743036a926675.
- ops.settings.workspace.notifications: versioned staff groups, event routes, four template editors, up to three escalation levels and personal 1/7/30-day analytics on canonical local. Manual office contact links only; no paid services.
- 75/75 Django + browser (1440/834/390), 35/35 frontend, build/check and migration drift passed. Separate real Chrome push 1/1: FCM 201, browser notification and signed displayed receipt. Codex pane staging endpoint rejected. Automated phone delivery OFF. No production deployment.

### December 18 | ops.settings.workspace | Operator notifications
- [QA](https://github.com/pzg8794/MLADIS/blob/867175694759b244bd1b51887304dc43872ee3fb/docs/qa/ops.settings.workspace.md) | source 3ea66d8e25f1da0675dc309c1d593686191a99fc | local c3edd6e49ccfe09bbc1329f1744cc2d37cf00557.
- ops.settings.workspace.notifications: staff inbox, personal topics, quiet hours, push and phone queue, one-time reminders. PARTIAL: approval, real device delivery, recipient groups, escalation and channel templates outstanding. Other Settings gaps audited in QA.
- 73/73 Django and Chromium tests, 35/35 frontend. Responsive 1440/834/390 inbox, quiet hours, preferences and persistence; Chromium synthetic push displayed; real encrypted request with intercepted network; SMS and WhatsApp simulated only. Local bell test removed. No registered local device or external delivery proof. No production deployment.

### December 18 | ops.settings.workspace | Notifications
- [QA](https://github.com/pzg8794/MLADIS/blob/c16dbeefc44795445d27b2e03a1862959261180f/docs/qa/ops.settings.workspace.md) | source 27a4f97a1ebd4d2e730d92e674669c61285a5747 | local 1f7279fa99e1a33d2c59473a786945e50c4c1f7c.
- ops.settings.workspace.notifications: June 13 channel layout, shared request email switch for guest and staff, recipient count and 7-day outcomes. Owner notes, not implemented: version Settings data by section with explicit Git publication, not just code branches. Revert changes selects a prior Git revision. Restore defaults targets the most recent Settings release explicitly designated stable/default by the owner, pinned by tag and SHA, never branch HEAD or factory values. If none is designated, do not restore. Preview the scoped diff, require permission and revision checks, preserve history by recording a new revision, and exclude secrets.
- 65/65 Django/browser and 35/35 Node passed. Isolated 1440/834/390 save, discard, cross-tab sync, navigation and persistence. In-memory mail, permission, stale edit, scope, redaction and test exclusions checked. Local signed-in readback and bundle parity verified. No production deployment.

### December 18 | ops.settings.workspace | Finance and Deposits
- [QA](https://github.com/pzg8794/MLADIS/blob/61f84207f01eb0e66559cc93be672bb6f8867fab/docs/qa/ops.settings.workspace.md) | source 624a63ec9866ba41df1089bf15ebcdd0b631f46b | local 053657d130557a8eff16482063f6a321ed1b77e1.
- ops.settings.workspace.finance_deposits: June 13 layout, permission-checked fixed deposit defaults, ledger periods, direct CSV and separately sourced owner-only Airbnb Paid totals.
- 60/60 Django and browser tests, 35/35 Node tests. Save, discard, persist, reporting periods, export at 1440/834/390; permission, stale revision, quote snapshot and protected content tests. Local signed-in readback and bundle parity passed. No production deployment.

### December 18 | ops.settings.workspace | Booking Defaults
- [QA](https://github.com/pzg8794/MLADIS/blob/fbc8df40a51cf3b16c4c1f26b845800bed4ebfeb/docs/qa/ops.settings.workspace.md) | source 4f3345ec3ac7c06323bf74fedd733fdf9a9c542c | local 67f22e8f9633daf8cfac798bedbc6b624dc616f8.
- ops.settings.workspace.booking_defaults: homepage stay + staff email preference; real policy, deposit, capacity, blocks and pricing sources. No new booking or financial rules.
- 23/23 Django/browser, 35/35 Node; isolated 1440/834/390 save, discard, navigation, inactive stay and stale edit rejection, public selection and linked routes. Local signed-in view and asset parity verified. No production deployment.

### December 18 | ops.settings.workspace | Branding
- [QA](https://github.com/pzg8794/MLADIS/blob/ad01f0d71a7ce971d0fc07dd89c16ab29881741d/docs/qa/ops.settings.workspace.md) | source 19d9fbc24922d2bf37c089b938cd1e889c6a67b8 | local 54cb81eb329583d19e7c559c63dc4177fd6f9bdd.
- ops.settings.workspace.branding: June 13 assets, palette, typography and previews. Existing SiteSettings and SiteContentBlock; CSRF, staff permission, stale edit protection, admin history.
- 15/15 Django/browser and 35/35 Node. Isolated 1440/834/390 uploads, discard, save, navigation, favicon removal, guest dark logo and rendered CTA color and heading font. Canonical health, bundles and signed-in view verified. No production deployment.

### December 18 | ops.settings.workspace | Business Profile
- [QA](https://github.com/pzg8794/MLADIS/blob/0b5ffb733e357051d698d4727d2eb2993c7c4e71/docs/qa/ops.settings.workspace.md) | source de9664080a3f58362efb13865dbe4a2c765b6a25 | local ce7cf78f0395acb5442ff0b838e02d5465f68d5a.
- Page ops.settings.workspace.business_profile on settings/business-profile. Name, contact email and public address; revision checks and Django history.
- Isolated Django/browser 14/14, Node 35/35, final focused 5/5 at 1440/834/390. Signed-in local readback. Other panels pending; no production deployment.

### December 18 | ops.navigation.sidebar / ops.console.layout | In-place workspace navigation
- [QA](https://github.com/pzg8794/MLADIS/blob/51d72aa7af63b090c9df69792694bbdca0eeeb13/docs/qa/ops.console.layout.md) | source 3f659930b360861eba12bf4a75cf6e97721cf00e | local fa9df4341b6658408c8a6fdd409592ffbf0c7ab6.
- 17 local views. Isolated 1440/834/390 route loop: no hard navigation after entry. 77/78 plus Guests rerun passed, Gmail 1/1 and Node 35/35.
- Back restored Admin scroll and selected order. Native downloads, account flows and financial submissions retained. No production deployment.

### December 18 | ops.maintenance.workspace | Smooth navigation
- [Local QA](https://github.com/pzg8794/MLADIS/blob/58ee997a9cbc23166b8ca8dbfd319f512e0216aa/docs/qa/ops.maintenance.workspace.md) | source 12a0035a38a10f930b5ad3e6fa028b2415dd8c4e | local 9e9ecbc0d89c42638ea47b8ff9e9f64c22c5afc7.
- Tabs, paging, filters, form saves and reports stay in the same document. Existing drawer and native exports retained.
- 19/19 tests passed. At 1440/834/390: no document reloads, Back restored table position, no page errors. Existing local tab returned to Open after Cancel.
- 21 complete, 10 open; no change to order disposition. No production deployment.

### December 18 | ops.maintenance.workspace | Verify 17 outstanding orders
- [Feature-by-feature results](https://github.com/pzg8794/MLADIS/blob/188266680d97866654a2e4d9bc80c2dc42a66241/docs/qa/ops.maintenance.workspace.md) | source c97c704d8c2354d7efab7c730d894915783b1eed | local dea416ba18e3a33107518e9e89958afdcda4feb1. No production deployment.
- Seven closed locally: reviewed quote, receipt states, Command Center, FairAgent, Settings, Admin access, QA learning exclusion. Signed-in Maintenance: 21 complete / 10 open. Linux, Git and Drive matched 31/31, named releases 21/21.
- Open: provider reply, Stripe HOLD, PayPal, real inbox delivery, four unconfirmed checkout starts, Workboard access policy, historical exceptions, inbox schedule, native release readiness and next Gmail backup rollover.
- 251/253 Django passed plus both path-specific skips passing separately; 4 offline inbox and 10 recovery checks passed. Earlier intermittent in-memory quote load retained in QA. Protected evidence SHA-256 32c2ce7e28e37a9fb6466d49c96c504c650e3bdd5464bc1bcb75e531ff64223c.

### December 18 | ops.maintenance.workspace | Order reconciliation and in-place browsing
- [Order-by-order evidence and tests](https://github.com/pzg8794/MLADIS/blob/aaf6ad61e5907949afdbf43b2beaaaf93abd4bd8/docs/qa/ops.maintenance.workspace.md) | implementation 6626938858785af15d57e580363396b0025b8a09 | canonical local 76a9e75ad483a3bfcc6074ccdb7a59072ea93277. No production deploy.
- 30 open reviewed against Git and protected Drive. 13 closed for documented scope, 17 retained; 14 total done including Homepage. All 31 local snapshots, Linux receipts, Git heads and Drive object hashes/lengths matched. No financial posting.
- Two scheduled Actions passes (50337670869, 50381274078). Linux timer published 13; replay zero. Manual sweep 50393451167 verified; one v001 per completed order, not a claim of scheduled creation.
- Viber covers on 31 orders, real property photos preferred. In-place panel with Previous/Next, Escape and browser history; 82/82 tests including 1440/834/390. Protected archive SHA-256 f021d6457aef60a7365e3e485a15c1d5cb82898a64add99467c59c61cefe51c5.

### December 18 | ops.maintenance.workspace | Linux publication and monthly labor
- [QA and recovery](https://github.com/pzg8794/MLADIS/blob/c696b1d1932166c0d1b2dc11e37310a852a849dc/docs/qa/ops.maintenance.workspace.md) | implementation cbc1569786dc692942228c9ad70214f0cfb37cf6 | canonical local 4602d646a4267597368c1fe2b92341c7789165f7. Local and private worker PASS; no production website deployment.
- Linux five-minute timer, Mac delivery only. 12:31 UTC with relay stopped: one queued completion and 31 verified. 12:36 UTC: 31 verified, 0 new. 31 work orders / 79 jobs; Git heads, Drive metadata and local snapshots matched. Reconnect to transfer offline edits. New feature IDs require registration.
- Homepage reconciled from three released jobs; 1 complete, 30 open. Authorized private registry writer. Corrected initial Actions 404; dispatch and replay verified one v001, scheduled release sweep not yet observed succeeding. Drive quota backoff recovered. 58 tests including 1440/834/390 passed. December: 23 estimates, USD 30,000 to 57,500 planning value; USD 0 recorded. Not a financial posting.
- Restricted QA archive SHA-256 9080439ccd30e9f383a4e0c55674f440c1e1cefea8a5cb133a373e5215bd21ef.

### December 18 | ops.maintenance.workspace | Unified dashboard and versioned estimates
- [QA and operating procedure](https://github.com/pzg8794/MLADIS/blob/9495aa9b30e3a0566b9e705d79a82bba30c57e78/docs/qa/ops.maintenance.workspace.md) | implementation 5e0247f59f5610e00cfbfc8e990e728866f7d797 | canonical local f42134692140b2354b890133c1edcae5512b56ac. Local PASS; no production deployment.
- 31 feature orders / 79 nested jobs; 85 unique primary and covered IDs, 106 Git revisions. Website-only estimate 709 to 1,364 hours at illustrative USD 50/h = USD 35,450 to 68,200. Not expense, measured effort or savings. No property costs or work statuses changed.
- Existing Mac agent (logged-in session, 300s plus pending changes) versions registered local catalogue and committed Workboard updates. One branch per feature; Done creates a release, not ordinary edits. No auto-classification of arbitrary commits.
- 54/54 passed including 1440/834/390 and simulated completion/reopen v002. Two interrupted batches recovered using verified folder ID. 31/31 private Git heads and owner-only Drive SHA-256 and lengths matched; unchanged replay 0. No pending items. QA archive SHA-256 a51ca4fb6b6249b1100750d1ba685016c48ce842844561812e80798914f0ceea.

### December 18 | ops.maintenance.workspace | One order per feature and verified v002
[QA and procedure](https://github.com/pzg8794/MLADIS/blob/a9e27bcd56d08e8064e4056a178931cdc32d353d/docs/qa/ops.maintenance.workspace.md) | [Catalogue](https://github.com/pzg8794/MLADIS/blob/5505b6ba83ae05e2517af9ab2ce25659b51cb387/docs/architecture/booking-neuron/ops.maintenance/feature-orders.json)
- Local 4ed54c1278a1bcf8b61bf35c9aa8745183be0e68, implementation 5505b6ba83ae05e2517af9ab2ce25659b51cb387. 31 website orders (30 inserted, 1 linked, 0 duplicates on replay) with 79 nested job descriptions. Git revisions are evidence only. The original June 20 property dashboard retains its own costs; website orders currently use a separate list. No apartment rows created.
- Synthetic editor to real private GitHub and Drive via explicit sync: four revisions, v001 retained through reopen and v002, all four archives and one photo read back. 50/50 tests including 1440/834/390. Protected QA ops.maintenance.workspace-e2e-5505b6b.zip SHA-256 be54b6204bb911fb0dc8ff1de23efac85bc3c6aa7001b5b31cbd407a67b2ee11. No production deployment.

### December 18 | ops.maintenance.workspace | Work orders and completion versions
[QA and operating procedure](https://github.com/pzg8794/MLADIS/blob/d98af152c62f61e91e3e22bc30d60be68f04b2ff/docs/qa/ops.maintenance.workspace.md) · implementation 4826496488b4ae4dbbef9570072e1d8133d25106 · canonical local 7737b3f44b367097f944b89cac24d5d1621f5fb1.
June 20 layout restored with actual order filters, metrics, assignments, photos, edits, status, reports and CSV. [Feature index](https://github.com/pzg8794/MLADIS/blob/d98af152c62f61e91e3e22bc30d60be68f04b2ff/docs/architecture/booking-neuron/ops.maintenance/index.json): private MLADIS-Maintenance work-orders/<uuid> per item, immutable v001+ completion references to owner-only Drive evidence. Only hashes and references in Git.
61 isolated tests passed including Chromium 1440/834/390; Django check and migration drift clean. Local health, empty list and editor verified. Local launch agent exited 0, no real orders. First genuine Git completion pending; branch/release transitions verified in isolation, not against operational data. No production deployment or provider calls.
[QA folder](https://drive.google.com/drive/folders/1S176xzZRuGQmHPkKjDUuiSkBYYRq_f8L) · ops.maintenance.workspace-4826496.zip · SHA-256 0c1315f6187953aa42d56f6b50d1872e17f78a86e3b1c40aa80bb41b9ac0c194.

### December 18 | ops.properties.workspace | Automatic local save publishing
[QA and operating procedure](https://github.com/pzg8794/MLADIS/blob/a40f9668536453d87b620979602a84743e005c81/docs/qa/ops.properties.workspace.md) · implementation f95f71bb2433b683b279626541da9f6ec64daf82 · canonical local b4303df3523a6cc548403796b7242d374e16985c.
[Parent](https://github.com/pzg8794/MLADIS-Properties/tree/9ecdfc6b6ede502eb3b2203125952422c7a39277) pins G-101 10a214d9fdd63b748acd277207b23bfa8e044ae4, G-102 e19bd4a1501dbcabe9ec4080c9be2008dd5bbe28, G-101-G-102 a7055ed024f33d5279145f92bdfba93c0db9cd46.
99 passed incl. browser 1440/834/390; Django check and migration dry run clean. First batch retained on Drive quota, recovered after read-before-retry. Local save -> queue -> launchd exit 0: 3 unchanged saves, no duplicate commits or business data changes. Verified child bytes, gitlinks, archives and all seven stable Drive indexes. Requires logged-in Mac. No production change.
Protected evidence save-sync-f95f71b.json SHA-256 d0f271c53297414ed857d0cec5bbe91917da830dc3a1665a9f70a690442ab83a (3573 bytes), five named principals. Independent review pending.

### December 18 | ops.properties.workspace | Three independent listing histories
Canonical local only. [Code and QA](https://github.com/pzg8794/MLADIS/blob/b46db7a08733ed549602ab7d8ca134905006d2c7/docs/qa/ops.properties.workspace.md) b46db7a08733ed549602ab7d8ca134905006d2c7; local fd8330058744d587b165f268b218dd49504876f9.
[Private parent](https://github.com/pzg8794/MLADIS-Properties/tree/b893187ef4785fb68164fec2c3ef44db442f56ac) b893187ef4785fb68164fec2c3ef44db442f56ac pins G-101, G-102 and G-101-G-102 as three private submodules. The combined dataset has separate channel and rating facts, two shared physical inventory references. Reviewed STAYS export, not automatic publication or fresh Airbnb verification.
93 tests passed including synthetic browser at 1440/834/390. System check and migration drift clean. Local read-only Codex check: 3 cards, G-101 and combined details, both unit links, gallery, calendar rates, origin and tunnel health, served CSS parity. Preserved unrelated local edits. No production change.
Protected evidence properties-b46db7a.zip, 1553210 bytes, SHA-256 0a95d7c166bd48b0208163fa2972d4ba53f3e9d5921e5f347475a7e9d11568a1; three stage indexes and all three individual snapshots verified. Owner and independent review pending.

### December 18 | ops.guests.workspace | Linux Git versions and daily Drive archive

09:20 UTC unattended Linux Guests run verified (59c4d51), 205 linked, one existing match, no additions or review, four notices not settled. Private MLADIS-Gmail raw/prepared/mined publishes changed encrypted objects every :20/:50 Eastern in batches of 100. Daily Drive backup no longer needs Mac/Codex. Manual systemd verification on 730f1fa6730c66236db25ed8dc6a32873177fc13 at 09:34 UTC: three encrypted objects, three SHA-verified stage indexes. 09:35 repeat left receipt unchanged. Next UTC day not observed. Mac database catches up when online. No production website or database changes. 140 tests/platform: 138 Mac, 139 Linux passed, remaining platform skips.

[QA](https://github.com/pzg8794/MLADIS/blob/bb44395d0d5d0a1f173397afd89392d99ad9a9af/docs/qa/ops.guests.workspace.md) | [Protected evidence](https://drive.google.com/file/d/10_9OrfBwvFnfsh8r5RCrJr3L3-opQJhT/view)

### December 18 | ops.guests.workspace | Linux register active; Mac heartbeat paused

Three Gmail readers and Calendar on the private Linux worker, every :20/:50 Eastern. Two manually started real service runs plus local hourly Calendar job and right-pane Load preview verified: one existing confirmation, 205 linked, zero gaps, duplicates or additions. Local guest writes and Drive replication catch up when online. Next automatic tick of new revision not observed at cutover. 134 local tests passed, 133 Linux passed + one browser skip. No production website, CRM or Paid ledger changes.

[QA](https://github.com/pzg8794/MLADIS/blob/dc42d13b4efffe46081ae87b320063982ddfdc21/docs/qa/ops.guests.workspace.md) | [Protected receipt](https://drive.google.com/file/d/1dog--ijFagsXYI251pIJMr8YMt_5LlEw/view)

### December 17 | ops.guests.workspace | 07:45 New York audit: BLOCKED

Device heartbeat 07:56:23-07:58:58: personal Gmail connector unavailable, no advance or adds. Earlier cursor 01:46:01. Current Paid source and three fresh feeds; 205/205 linked, zero gaps, duplicate spans or name holds. Linux Calendar, reference comparison and notices succeeded separately; no full Guests timer. Keep scheduled success unclaimed. No refresh, search, rescan, backfill or runtime changes by audit.

[QA](https://github.com/pzg8794/MLADIS/blob/4c5e23ca7758999d59187b048b82c43401e3ccf6/docs/qa/ops.guests.workspace.md) | [Protected audit](https://drive.google.com/file/d/1tYmkZAiAU2LnU6MUKJMeeVYAe9Lp04MT/view)

### December 17 | ops.guests.workspace and ops.payments.workspace | Gmail pipeline

Linux reader 3c7d6679fc8ce9e48f99806ad9c7024e5e5d0ab6 :20/:50 ET, three existing read-only grants. Actual scheduled 13:20 UTC PASS; local 0c41c5f92400e7d63735809c90f3db5388a28998 consumed that checkpoint on demand. One already linked confirmation; four notices; 203/203 Paid unchanged. Private MLADIS-Gmail raw/prepared/mined bindings verified. Drive throttled; external connector readback completed, local queue zero. Mac 130/130; Linux 129 pass, Mac browser skipped. Local owner page pulls; no production site deployment or automatic CRM/settlement. Stripe HOLD.

[Guests QA](https://github.com/pzg8794/MLADIS/blob/57a9146b0d87af485477934f03fefbf8f5a05acf/docs/qa/ops.guests.workspace.md) | [Private registry](https://github.com/pzg8794/MLADIS-Gmail/tree/e1fc0bc5c68a37bfe61edfaa48129b94f558f49e) | [Protected evidence](https://drive.google.com/file/d/1nx1d4NsnDfH47Bz-CoD2MRhR8MBbZ-uX/view)

### December 17 | ops.calendar v20 / ops.payments.workspace: Gmail payout inbox

Private Linux reader 059d10bdb2d2b38e9de6f88c1fea133038b3d74c plus local 87bb45f6b73ae766d84af3746c93ea2306c32846; source 93f778e96f15c84e81e4151bb5fde7ed84cc0e5d. Calendar 12:42, guest comparison 12:44 and Gmail 12:46 UTC autonomous PASS. Three read-only grants, four unique real notices matched to stays and Paid amounts on bounded initial pull; no new money during timer run. Local hourly catch-up verified. Sent and Paid dates kept separate, no settlement writes. Payments > Payout notices > Load from Gmail. 124/124 Mac + Debian each, 1440/834/390 controlled Gmail transport; real owner render four matches. No new browser OAuth consent tested. No production site deploy, Stripe HOLD. Confirmed Paid reporting remains separate. Receipt SHA-256 23975ea81211ebcd85e1d7ca55e7458927c3f3002d9c2700114f5835873eb832.

[QA and operator instructions](https://github.com/pzg8794/MLADIS/blob/3534ca4517d685836ab360be0cef539dee9256ff/docs/qa/ops.calendar.workspace.md) | [Protected receipt](https://drive.google.com/file/d/1lxkRx1IByDj3K_qkmIyiola1Rc9Fpk2e/view)

### December 17 | ops.calendar v19: Linux Paid catch-up

Worker 5faccb448d492ba2e29eec24da885bf320733833 adds verified missed-batch catch-up. Isolated actual report replay with prior independent control reproduced canonical ledger read-only; 117/117 on each Mac and Linux. Scheduled mail deduped; new money fixture only. No verified free recurring Paid source, automatic independent total or unattended owner publication. Host Tools is a separate rental service, not website hosting; no integration or spending authorized. No production deploy. Stripe HOLD.

[Calendar QA](https://github.com/pzg8794/MLADIS/blob/152a4b820fbe2d588b87a4a71eb63abacd9923aa/docs/qa/ops.calendar.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1lUXU4XC0VIi-c9Rzkm-Cook13AlbsYmm/view)

### December 17 | ops.calendar v18: private Linux Paid projection

Worker 0bbdac13fc5bb6ae7fdacc833e98f22b47ea7ad2: private same-day cache, verified dates checkpoint and crash replay. Real Workspace export replay with existing independent control matched canonical/Drive; new payout fixtures only. 115/115 each macOS and Linux. Not fully unattended: authorized recurring payouts source, independent control delivery and canonical owner publisher still open. No notices counted as settled. No website deployment. Stripe HOLD.

[Calendar QA](https://github.com/pzg8794/MLADIS/blob/ed51afbe3c4c913bb0137942cd997cc1d7c1d74f/docs/qa/ops.calendar.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1Oi8y4M_ZQ5_-B1Sh8Zlo1aiP9pp-NPa2/view)

### December 17 | ops.calendar.workspace v17 and ops.guests.workspace consent video

0516c69d867d6411f9994f4746db2fff3c6c4331 separate Linux worker. Airbnb manual Paid CSV via Workspace gave a signed link. Scheduled 10:12 UTC verified_replay against existing CSV; 10:17 already_checked. No duplicates. 107 tests passed each macOS/Linux. Fresh additions isolated only; request, independent total and local publication still required. Protected 149-second English Google demo verified; temporary callback removed and original settings restored. Review updated offline disclosures before submission. No production website release. Stripe HOLD.

[Calendar QA](https://github.com/pzg8794/MLADIS/blob/403c64739bcf0f7f3cbc09e1b9eba2accb06ff66/docs/qa/ops.calendar.workspace.md) | [Guest QA](https://github.com/pzg8794/MLADIS/blob/403c64739bcf0f7f3cbc09e1b9eba2accb06ff66/docs/qa/ops.guests.workspace.md) | [Protected evidence](https://drive.google.com/file/d/17EJGmQ7sX_VCmU-XX4RTZJV23YiRerfr/view)

### December 17 | ops.calendar.workspace v16: real Paid validation, publication still local

c19981bfdffb67bcc77d4513d097acd202185e0d private worker only. Scheduled Linux 09:30 UTC validated a manually supplied all-dates Paid CSV and independent control. Canonical local dry run, apply and Drive readback PASS through Dec 17. All owner entries matched, no new transfers. 102 tests each macOS/Linux. Three mailbox checks PASS; payout notices remain unconfirmed. OPEN: supported automatic export and control, authorized publication handoff, background-use disclosure and complete Google demo. Verification not submitted. No website deploy. Stripe HOLD.

[Calendar QA](https://github.com/pzg8794/MLADIS/blob/a85ab21cf1bd6e7c288705edaf460028a7ce03f0/docs/qa/ops.calendar.workspace.md) | [Restricted evidence](https://drive.google.com/file/d/1fPLuqvV2VcOoDyczAI3VWxO-_E6uXnO0/view)

### December 17 | ops.guests.workspace: Linux notice monitoring active

Separate private worker 2191ba2f846ef8445620d930b15d91c2448a33c8: real hourly systemd sequence 07:05 Calendar (3/3), 07:15 comparison, 07:20 notices UTC verified by trigger, invocation and receipt. Three read-only Gmail grants checked. Two unconfirmed payout notices; replay added zero. No new guest during run. 96/96 macOS and Debian each, 19 scheduled isolated checks. Google callback removed, original URLs restored. Restricted verification outstanding. No production app deployment or CRM writes. Paid still needs actual export; notices are not settlement. Stripe HOLD.

[Guests QA](https://github.com/pzg8794/MLADIS/blob/5ee1f802f9484b5d9db4465e885ed8f20ef01278/docs/qa/ops.guests.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1TN8ZXgWR8YldHeh2DiCaIE0sp-fwxFMd/view)

### December 17 | ops.guests.workspace: name resolved, Linux sync partial

Canonical 81f1207: targeted roster and authenticated notice matched, backed up and corrected one linked name; 205/205 stays linked, no duplicates or name holds. Linux Calendar and comparison timers active. Updated private reference inputs, retained 55 mail holds; read-only recomputation 3/3 current, not a new scheduled receipt or guest import. Review candidate b7dbb204f962409bbc3b660a5f69c370c0bd375b isolated PASS 90/90 macOS and 90/90 Debian, not installed. Unattended ingestion still needs compatible worker and authorized writes, server Gmail grants, Paid feed and Drive access. Paid through Dec 16. No production deploy. Stripe HOLD.

[Guests QA](https://github.com/pzg8794/MLADIS/blob/fd545b1048d7c656223eb3883a7bf230d50fc9b0/docs/qa/ops.guests.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1p072DZ9vfgUzSvq3enhhCE2fmfcwYlAG/view)

### December 17 | ops.guests.workspace: local Airbnb reservation sync

LOCAL VERIFIED. Canonical 81f1207694382ce500e68a718d0249a265036ee6, integration 8145048a5a2a9420c27a666ff8c2a8fb8c8491cf. Existing device Guests job updated and read back; hourly Calendar and signed-in Paid remain separate. 82 integration and 59 overlapping canonical tests passed. Manual incremental sync and replay: 205/205 linked, zero duplicates or inserts, one linked name variation held. Three live feed identities matched; owner Payments and Reports agreed through Dec 16. Prior Paid receipt predates corrected ledger; next signed-in Paid run and unattended sync not attested. No new live transfer, production change or Stripe activity. No server rollout.

[Guests QA](https://github.com/pzg8794/MLADIS/blob/4c4b4d929ce11d90dfe8fd3bc718c7ea5553b7e3/docs/qa/ops.guests.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1q15DGNwLL1HAFxlHbwGSpaWj2TFaaJrV/view)

### December 17 | ops.reports.workspace | Historical guest links reconciled

LOCAL VERIFIED on unchanged d4005750f62789f5eafca76b5d00c594172bda44. Targeted Gmail calendar evidence, Airbnb host records and the reviewed Paid ledger agree. Three ready, three linked, repeat preview blocked duplicates. Calendar year 2023 now 44/44 and all current channel spans 205/205. Prior profiles, bookings, cash, inventory, rolling-year totals preserved. Backup and 1440/834/390/320 readback passed. No production deployment; Stripe HOLD.

[Reports QA](https://github.com/pzg8794/MLADIS/blob/d955dc472b5d4989b4252c392bea68b248b8754e/docs/qa/ops.reports.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1oOhZCt66G68xA0mPIwZafqadp9nr5SLF/view)

### December 17 | ops.reports.workspace | Annual guest links reconciled

LOCAL VERIFIED on unchanged d4005750f62789f5eafca76b5d00c594172bda44. Both supplemental Paid stays matched targeted Gmail and Airbnb host records. Reviewed import: two ready, two loaded, both already loaded on repeat preview. Annual guest coverage 30/30, no change to bookings, money, inventory or prior guest records. Three 2023 links outside scope. Backup, desktop/tablet/mobile readback and protected index parity verified. No production deployment. Stripe HOLD.

[Reports QA](https://github.com/pzg8794/MLADIS/blob/9fb74d9249fa06bce5bfb3b5b7a303b9f44335a8/docs/qa/ops.reports.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1Lx4jY7ROuRb3LdMu1-asdfbFb6cqjIko/view)

### December 17 | ops.reports.workspace | Reports and Analytics

LOCAL VERIFIED d4005750f62789f5eafca76b5d00c594172bda44 (implementation c77afd2bf4f412b9d2650baaef5fce8994d3aa9d). Calendar arrivals, physical unit-nights, direct demand, owner-only Airbnb Paid and guest matching now use the selected period. One exact host match loaded via reviewed Guests; default period complete, two older links still unverified. 80 Django including browser and 35 Node passed; canonical local 320-1440 and served hashes verified. No production deployment; Stripe HOLD. Independent review pending.

[Reports QA](https://github.com/pzg8794/MLADIS/blob/2d74bcc0fc16aaaa74049bc23ef86ae4e076b998/docs/qa/ops.reports.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1ncBI0J-ZYbA2furlM1iXEfBb7BBHidL5/view)

### December 17 | ops.deposits.workspace | Hold reconciliation

LOCAL abe63cf594e7dcbe9e0f4144d1d27ef7edae0183 (implementation d6c15b839065128ede94a071e0e454f4fbd0ec7c). All six presumed authorizations were test-mode records, not live funds. One shared intent. No verified live holds; four historic checkout starts remain provider-unverified. Test history retained outside financial totals. 64/64 including Payments and Deposits at 1440/834/390. Production untouched; Stripe HOLD. Please review. Separate recommendation: share the Deposits UI components while retaining Payments services and channel controls.

[Reconciliation QA](https://github.com/pzg8794/MLADIS/blob/f5bb213c9ca8b752f97b14ee2cb44fbdcd2dc3fb/docs/qa/ops.deposits.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1jw5GvCHRAPojMltyQ2cTfv6I6ulQK9Df/view)

### December 16 | ops.deposits.workspace | Deposits and Holds

LOCAL VERIFIED a636bb2d65b74cb137de10dcad1acedc0d4626bf (implementation af30fcc84a2c466154d8dc883da3fa5125b1635c). Direct records only; no invented approvals, expiry, refunds or Airbnb holds. Django 62/62, frontend 35/35, focused rerun with Retry 10/10. Signed-in list and detail at 1440/834/390 passed. Provider release simulated only, email in memory. Production untouched. Stripe HOLD. Independent review requested.

[Deposits QA](https://github.com/pzg8794/MLADIS/blob/08723274eebd4ccdd6c85378ae1547c48ee42f95/docs/qa/ops.deposits.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1GX0GBW6bsbL82oX3hc1liOiPLr1-Fe7d/view)

### December 16 | ops.console.layout and ops.payments.workspace | In-app Back and direct balances

LOCAL VERIFIED `a2d39f3995815568b6332dd85f4de321794ee56b` (feature `3f5062da14251e525815ee235be67e136cb07e3e`). Shared Back returns through marked console GETs or safe parent. Confirmed Analytics -> payout page 2 -> page 1 -> Direct at 1440/834/390 in the signed-in local pane. Direct numeric zero when currency is known and records exist but none completed; Airbnb payouts separate. Fixed second-Back marker loss and reduced-motion sidebar keyboard timing. Final 21 Django/browser + 35 Node passed. Protected Payments v6 read back. Owner edits preserved. No production or provider activity. Stripe HOLD.

[Console QA](https://github.com/pzg8794/MLADIS/blob/82fed842de15ea9ed5704f45ebd01307531fc52a/docs/qa/ops.console.layout.md) | [Payments QA](https://github.com/pzg8794/MLADIS/blob/82fed842de15ea9ed5704f45ebd01307531fc52a/docs/qa/ops.payments.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1iIX9SYxo6RPj91tQp1D4XgEqjwM7nRUJ/view)

### December 16 | ops.calendar and ops.payments.workspace | Cancellation reconciled

LOCAL VERIFIED. Exact Airbnb printable status matched both targeted Gmail notices. Zero pending; unchanged transfers and counted ranges, one corrected payout note and derived reference. Local browser and protected mirror verified. No inventory or application change. Production and Stripe HOLD.

[Calendar QA](https://github.com/pzg8794/MLADIS/blob/90c44b47a180aee32acd94390556960cc83a4055/docs/qa/ops.calendar.workspace.md) | [Payments QA](https://github.com/pzg8794/MLADIS/blob/90c44b47a180aee32acd94390556960cc83a4055/docs/qa/ops.payments.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1f7SRwdGPZgMYVoePdozYJvgRs7gWkmAG/view) SHA-256 48068c81d027bf2e8a9e2e8df091c77c4f51ce7de68d68f383a6f6f65309cd47

### December 16 | ops.calendar and ops.payments.workspace | LOCAL VERIFIED

Canonical local 8e7fa3034af63d8ac3d8fe9104dcd29209636d56: five missing spans from two reviewed transfers restored. One unsupported cancellation reclassified as pending, excluded from occupancy until the exact host record confirms its disposition. All amounts and statement references unchanged. Owner-only search, fixed pagination, page size and expandable line notes verified at 1440/834/390. Isolated suite 76 passed + gated Guests browser passed separately. Production and Stripe HOLD. Independent review requested.

[Calendar QA](https://github.com/pzg8794/MLADIS/blob/f7722da95bb11881ecff91eb6c814adfec699d5d/docs/qa/ops.calendar.workspace.md) | [Payments QA](https://github.com/pzg8794/MLADIS/blob/f7722da95bb11881ecff91eb6c814adfec699d5d/docs/qa/ops.payments.workspace.md) | [Restricted evidence](https://drive.google.com/file/d/1_nwiM8Pc92P_uTkzBGNNFFP_LOa9cmWs/view) SHA-256 43d62c57ba724dc1164d237d84f4ad4a70894b34191c34a94a85073ca46db1e0 (includes Calendar receipt reference).

### December 16 | ops.payments.workspace | Host reconciliation v3

LOCAL VERIFIED 857c3f221c1bdbaa5c351fbc6146bf4ce6d0837c (feature 553355639aaafaf5fba829d877360386dc91f458). All previously flagged transfers balanced to posted signed components. Original statements unchanged. Targeted Gmail, Airbnb Paid and Messages; no customer contact. Separate Calendar review needed for extra lines and cancellation discrepancies; no guest, inventory or invoice edits. 72 tests passed including browser 1440/834/390. Local 1440/835/390 totals, fit, search and clear verified. Independent review requested. Production and Stripe HOLD.

[Payments QA](https://github.com/pzg8794/MLADIS/blob/9151a8a698edc2e3e8617a4bbcb39945af10779c/docs/qa/ops.payments.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1b1VfG1QupB9L7TBb8nzvsbCygt1yY-ax/view) SHA-256 3568b6ba6e0ae5c957ffbddf817db5d8f04de345b27f13f313ad9c7fa5c438ac

### December 16 | ops.payments.workspace | Airbnb host statements v2

LOCAL VERIFIED a217d6f1c893344f65636099b1442aae7c5f04a4 (feature b5948f1534c32266c39c857dbff2139f27b41bef). Separated direct collections and mapped Airbnb Paid. Matched internal host statements only, not official invoices or guest charges. Unresolved rows remain flagged. Identical private rerun; 71 tests passed including downloads 1440/834/390; signed-in local totals, counts and fit 1440/835/390 verified. No guest contact or financial mutations. Independent review requested; production and Stripe HOLD.

[Payments QA](https://github.com/pzg8794/MLADIS/blob/627a191783ba033e139bc4e6fded37fbf1d03a7b/docs/qa/ops.payments.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1DRmBcfXrL1CxJx385sJzNxE_hRR-FiYG/view) SHA-256 397b3534b774d9c94a22f6120158898a04d39ab79e14459de3cbc42945330c8f

### December 16 | ops.payments.workspace | Local verification complete, review requested

Canonical local 392bb3bbdb3163fd0334aef298f518e3c5446d84 (codex/payments-local-20261216). Direct filtered currency totals, reviewed invoice actions, CSV and HTML downloads, linked deposits, responsive dates, owner-only Airbnb Paid and existing guest import. 70 isolated tests passed including 1440/834/390; actual local GETs, December Paid reconciliation and linked hold selection verified. No live writes to financial records or mail. Production, Stripe and Google submission remain on hold.

[Payments QA](https://github.com/pzg8794/MLADIS/blob/7dc51c1417498c9256637a1a5dd0e9f8e815fa98/docs/qa/ops.payments.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1ah_tBdXuPA6ZtTSDZsCo6-09b3pukXpg/view) SHA-256 fbd9cc06fdc25e3c8abdbafec4588e1580bfcfcb15e6fd5227c9a34f52e64178

### December 16 | ops.guests.workspace and Calendar | verification demo and Paid retry

Business channel Studio confirmed redacted unlisted existing-grant demonstration (protected link in receipt). Interactive Gmail update: zero new notices or saves. NOT submitted: owner requested disclosure review first. Linux Calendar and comparison timers active at 23:05 / 23:15 UTC. Paid projection resume after a partial Drive failure: reproduced, repaired, 66/66 Mac and isolated Linux, systemd verify pass after supplying missing Linux test inputs. No live Paid or full Guests activation. Still need approved daily Paid source plus all-dates control, owner ledger, server mirror and compatible runtime; separate approved offline grants for mail. No full rescan or web deploy. Review requested.

[Guests QA](https://github.com/pzg8794/MLADIS/blob/e1611271fdc3b958acfdd9ab5e8a7146387ff247/docs/qa/ops.guests.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1fYjVN6JylDxbDCqL8pC-NKJzDsx76jDM/view) SHA-256 827fa15ca8dfc7e8fa6c14f6f864cedc12bd869dc7e916bd748798b2a0c46434 | [Paid fix](https://github.com/pzg8794/MLADIS/commit/aeecc08354fd58a7c1f6fa30ee35946ef0f65d35) | [Calendar QA](https://github.com/pzg8794/MLADIS/blob/7e2ad53278457ffd94a54801d0561b7a48a5731c/docs/qa/ops.calendar.workspace.md)

### December 16 | ops.guests.workspace and Calendar | Google demo draft, Paid reconciliation

[06a6472](https://github.com/pzg8794/MLADIS/commit/06a64720c73e16c33325ee572c501592a84688ce) reduces redundant Drive writes using the Git feature binding; tested only, not deployed. 64/64 focused tests each locally and on isolated Linux. Actual incremental host preview passed; recovered aggregate Drive readback. Google demo draft private, not submitted: first-grant identity challenge and disclosures outstanding. Current Paid snapshot matches December dashboard, protected mirror and Linux comparison input. Daily source, worker bindings and independent grants still absent; do not retire fallback. No website release. Stripe HOLD.

[Guests QA](https://github.com/pzg8794/MLADIS/blob/e81fca307ff7ff2cecb31187091912ffda262bfb/docs/qa/ops.guests.workspace.md) | [Calendar QA](https://github.com/pzg8794/MLADIS/blob/e81fca307ff7ff2cecb31187091912ffda262bfb/docs/qa/ops.calendar.workspace.md) | [Protected verification](https://drive.google.com/file/d/1fR0nqV8Ldan0ltZ3e7VMC0vaQAHFMYAf/view) SHA-256 ceaed367ced05538452876979cb5049138116697b29a60e90f5d6a4ed000e56f

### December 16 | ops.guests.workspace + Calendar | Unattended comparison only

Linux worker [4f1c1ec](https://github.com/pzg8794/MLADIS/commit/4f1c1ec03fe6517540e7832feb055417da2b0942) ran under its persistent timer after Calendar, independently of the PC. All 52 legacy rows classified, no automatic identity merges. 63 focused tests passed on each of local and isolated Linux; no schema drift. Paid total and latest three anchors matched manually; email timing differs. Restricted Gmail submission awaits an actual demo and disclosure. Keep fallback until the three grants, trusted daily Paid source, compatible worker and private mirror have scheduled readback. No website release. Stripe HOLD.

[Guests QA](https://github.com/pzg8794/MLADIS/blob/37350b6f573d9504eccb6a64d24910a444a4480f/docs/qa/ops.guests.workspace.md) | [Calendar QA](https://github.com/pzg8794/MLADIS/blob/37350b6f573d9504eccb6a64d24910a444a4480f/docs/qa/ops.calendar.workspace.md) | [Protected verification](https://drive.google.com/file/d/1pNYbwn36fsAOkScHobGz5cumP-1y6RXx/view) SHA-256 6ca8f049552babf00504d79b19bacb790048af83ca012a2bd876fc9d6bdefe3b

### December 16 | ops.guests.workspace and ops.calendar | Linux cutover not active

Existing OAuth app In production; branding verified; Gmail read-only declaration saved, data access unverified. No mailbox grants issued. Paid de23af7, Guests b36f95d, integrated checks 34a27c9: 58/58 isolated on Mac and VM; both unit pairs validated. Live read-only: three current Calendar feeds and two reviewed reservations but zero linked host profiles. Admin Calendar Analytics consumes Paid, not a source. Next: accurate Gmail disclosure and demo, three server grants, supported daily Paid feed/control, restricted mirror, compatible runtime and reviewed links/checkpoint. Retain fallback until unattended receipts pass. No full scan, site release or Stripe work.

[Guest QA](https://github.com/pzg8794/MLADIS/blob/108311a18b10cfcb0422fb186ba60b8998214eb5/docs/qa/ops.guests.workspace.md) | [Calendar QA](https://github.com/pzg8794/MLADIS/blob/codex/calendar-operational-20261215/docs/qa/ops.calendar.workspace.md) | [Guest receipt](https://drive.google.com/file/d/18bfzDn_cIpqin_JiA0NlQqhMAdiBQ2Vy/view) SHA-256 8eb77b5827bf95a4cfbb7dced3a9112deabb70100d3b541bc8b02eea39bd8d67 | [Calendar receipt](https://drive.google.com/file/d/1kIMkZMU1Aso-QJSLxTJAQi8M1R4VNRzY/view) SHA-256 97c12f45c1b4a7c48dd4e6bcde618b06f38ed0662b262df70b9476d93c1ed68a

### December 16 | ops.calendar, ops.reservations.workspace and ops.guests.workspace | Linux partial cutover

Linux Calendar worker 1767d2c1299f238f89aec2b966758ad7ce031ec5 active hourly at :05 and 07:42 Eastern. Real :05 systemd run (feed-only), then combined service and transient timer verified: 3 feeds, 9 distinct availability ranges, 2 Reserved references matched, 0 corresponding server guest links. 50 focused tests passed. Private reference projection only, no web release, no direct or guest inserts. First 07:42 not witnessed. Device fallback still required: offline read-only grants for both owners, agent IMAP, server Paid source/anchors/control, restricted Drive and compatible reviewed guest intake/checkpoint pending. No rescan. Stripe HOLD.

[QA](https://github.com/pzg8794/MLADIS/blob/1a447c2594577bed98773031deb0cac0cae96de0/docs/qa/ops.calendar.workspace.md) | [Protected Calendar](https://drive.google.com/file/d/1gDbC4nca6Ob47uScNzaG5LODBbTAuEqP/view) SHA-256 c16498691cf1aa94576d6008c27ede0b5721edcfc559ae1c312e21cc5a71ea78 | [Guests](https://drive.google.com/file/d/1dPSn1ah98vR5uA2HDehmzCwCVTBsWA_K/view) SHA-256 54d43052dd40437ede7b4b41fae03a95a9b8977795092a15d5b636d5c821b702

### December 16 | ops.guests.workspace | Roster resolved; Linux cutover blocked

Exact host roster and authenticated notice agreed; updated only the corresponding linked Airbnb names locally after backup. Replay Already loaded, 199 links, zero gaps, duplicates or name holds. No full scan. Linux candidate c7023ba5652a73d067703ffb9de9be5d6a78cb53: 26 tests passed; VM unit verification passed, no installation. VM lacks deployed Guests/Calendar, current Paid/feeds and Drive binding; owner Gmail offline grants missing, agent IMAP rejected. Existing Mac jobs remain fallback. First unattended check scheduled Dec 17; no success claimed. Please review this bounded cutover and the required server source bindings.

[QA and handoff](https://github.com/pzg8794/MLADIS/blob/a3a21c38ab33f5e981cc6c2b0cd4954797189232/docs/qa/ops.guests.workspace.md) | [Protected evidence](https://drive.google.com/file/d/1lojvIfXCYz2GqLz_IVE_N9oNF-pTza6e/view) SHA-256 `a45bb1788f17de76fc22f0c67cc01f80a215e3030c04f2c91c663ad6c983a631`

### December 16 | ops.guests.workspace | Three-mailbox daily refresh

Local only: a4ca65dcb03fea360e20cb564ae3f9a9a7d28ad6 on application 35a44f8619a2447c758fd9c26d41911a6692f697. Updated existing 07:45 New York heartbeat. Manual real-source verification and two incremental replays: three business confirmations matched existing stays; one name difference held, no identity changes. Personal and agent zero new. Three fresh feeds, 197 Paid + 2 iCal links, zero gaps or duplicates. No full rescan, deployment or real insert. 21 tests passed. First unattended receipt pending Dec 17.

[QA and runbook](https://github.com/pzg8794/MLADIS/blob/7040b3c3067ee445e1b8fee8fdc6ba7c205b8e79/docs/qa/ops.guests.workspace.md) | [Restricted verification](https://drive.google.com/file/d/1AdHHQZqxFzQfwnxZem-gFxDFerkvOAV-/view) SHA-256 `9fcf96162a2381338c469a5fe7dac8a7f6cd6b238b04aea7bc40e3a29980bcf4`

### December 16 | ops.guests.workspace | Two Gmail exceptions closed

Canonical local 35a44f8 unchanged. Exact-code Gmail, Airbnb host details and Calendar verified: one superseded checkout already linked, one canceled stay excluded. Pending 2 to 0, all 199 guest links and 408 seen IDs unchanged. Replay checks passed; no mailbox rescan, no guest writes, no production change. Continue targeted updates only.

[QA](https://github.com/pzg8794/MLADIS/blob/fbd7b1e2680a0caca329700273b97a82322020b3/docs/qa/ops.guests.workspace.md) | [Restricted record](https://drive.google.com/file/d/1uI2RZEK2vLRV5LcB2Jug7HUl_gPSwObX/view)

### December 16 | ops.guests.workspace | Gmail one-time baseline and incremental readback

Local 35a44f8619a2447c758fd9c26d41911a6692f697. 408 unique Airbnb notices in initial scan; real follow-up zero new notices and two unresolved rows, 199 linked records unchanged. Empty Gmail list 204 corrected. Signed review required. 16 Guests + 15 sign-in checks passed; browser rerun passed at 1440/834/390. Aggregate Drive progress verified twice in place. No guest writes or production deployment. Keep history closed; investigate only specific Calendar or parsing exceptions.

[QA](https://github.com/pzg8794/MLADIS/blob/0630b0ab6348612d108eea61fba5957d03f278b8/docs/qa/ops.guests.workspace.md) | [Restricted record](https://drive.google.com/file/d/1R7JHHI78egCC2OEXNZ2NerBMS2nYox83/view)

### December 16 | ops.guests.workspace | Google tester verified

Local d594e65, no application change. Exact client matched. Single tester persisted; prior 403 replaced by Google Testing notice. Gmail API Enabled; owner consent and browser import still pending. No new guest writes or production deployment.

[QA](https://github.com/pzg8794/MLADIS/blob/eb38313c87b2582bb751e3671c6746fa32254026/docs/qa/ops.guests.workspace.md) | [Restricted record](https://drive.google.com/file/d/1N9I_7LETDYOnME7Fjt6JLnUG685hepuC/view)

### December 16 | ops.guests.workspace | Guest table pagination

Canonical local d594e653eb4e8657c2a36358438897b6a03a3ba3. Count and pagination outside the row scroller. Next, Previous and bottom-row reachability verified in the existing pane. 1440/834/390/320 no pager clipping or directory overflow. 14 Guests tests passed. No production or OAuth change.

[QA](https://github.com/pzg8794/MLADIS/blob/4f38bfe647e1ab16abdd73fb941593ed72332b45/docs/qa/ops.guests.workspace.md) | [Restricted receipt](https://drive.google.com/file/d/1ROtyPuR6O2IYE7SgKquFcNWCpFfE6E_r/view)

### December 16 | ops.guests.workspace | Gmail and daily reconciliation

Canonical local 91e584722e010d7353be6baa22339039b83c241a. Seven linked; 197 historical + two upcoming covered. Three canceled exclusions, one historical confirmation held outside Calendar. 29 checks passed incl. synthetic Google and real local Django test browser. Gmail parser recognized five real connector samples. Local Google chooser 403: tester approval needed; Gmail API enablement unverified. Daily refresh active, first scheduled run pending. No production.

[QA and runbook](https://github.com/pzg8794/MLADIS/blob/544cdec8e0d640885c4b558c33feba11d14662cf/docs/qa/ops.guests.workspace.md) | [Private evidence](https://drive.google.com/file/d/1bKOQqpT5rOAnRaJUtTeRcbb_H3Hs5Rh1/view) | [Git index](https://github.com/pzg8794/MLADIS/blob/544cdec8e0d640885c4b558c33feba11d14662cf/docs/architecture/booking-neuron/ops.guests/index.json)

## December 16 - ops.guests.workspace | reviewed Airbnb intake

Canonical local ebb2ac909a37d40d26203e9554c3f0f4ec320317: Guest directory, create/edit, linked stays, message safeguards, filters and reviewed imports. 192 reservation-linked Airbnb records (190 historical + 2 upcoming), four held, zero new on replay. Separately, seven non-canceled Paid spans still lack a guest match. No identity guesses, user accounts, real messages or production changes. 512 Django passes, 5 skips, 35 frontend passes. Local responsive checks passed. Review remaining unmatched evidence; Stripe HOLD.

[Guests QA](https://github.com/pzg8794/MLADIS/blob/d26c990e4b8613371ae11349a5a12c2b47686451/docs/qa/ops.guests.workspace.md) | [Composed index](https://github.com/pzg8794/MLADIS/blob/d26c990e4b8613371ae11349a5a12c2b47686451/docs/architecture/booking-neuron/ops.guests/index.json) | [Restricted evidence](https://drive.google.com/file/d/1TzePMXtpKlFUv7_c4K6rZDPjDBrJLaaq/view)

## December 16 - Operations console responsive workspaces

Local cdf9b47d31f5252ed31bc603ac7bca0bbf10e7a1: shared automatic resizing and keyboard scrolling across React and Django console pages. 35 tests passed; 17 workspace views plus six alternate paths passed 161 resize checks. Five selected-record layouts and four Settings sections verified. No production deployment or business-data changes.

[Console QA](https://github.com/pzg8794/MLADIS/blob/fd6dbb86b352424820135fb0a3829a7666feb7d1/docs/qa/ops.console.layout.md) | [Restricted evidence](https://drive.google.com/file/d/1jC5mMtT3p9IcNtEBqu0nGzNvZx7eSeSG/view)

## December 16 - ops.calendar.navigation and ops.reservations.workspace v9

Local f52f0a621038254c07db6475d391abf0b782bbe7: responsive Calendar, List, Rooms, Analytics, Reservations and New reservation. 32 tests passed, six sizes verified. No transactions, sync changes or production deployment.

[Calendar QA](https://github.com/pzg8794/MLADIS/blob/fc469f587b6704f45869d51824f1e7fd9a073816/docs/qa/ops.calendar.workspace.md) | [Reservations QA](https://github.com/pzg8794/MLADIS/blob/fc469f587b6704f45869d51824f1e7fd9a073816/docs/qa/ops.reservations.workspace.md) | [Restricted evidence](https://drive.google.com/file/d/1-a-NIh_Rp421k9hVIoenKRp9TwXfhjJ1/view)

## December 16 - ops.calendar.navigation v8: Rooms and Nights

Canonical local 0d89e2add5664a3496a5339ca646edd4cbcce66c: responsive stay selectors, independent Nights scroll, keyboard and paging controls. 24/24 tests, 320-1440px resize and March 31 verified. No production or sync change.

[QA](https://github.com/pzg8794/MLADIS/blob/81d406dcbf46f203c38f267eda352d3816ac276f/docs/qa/ops.calendar.workspace.md) | [Restricted evidence](https://drive.google.com/file/d/1vCBbsHrq5hFqvH6Niw90o-GpPXFwiKkV/view)

## December 16 - ops.calendar v7: verified owner and Paid refresh

[Canonical local 790e41a](https://github.com/pzg8794/MLADIS/commit/790e41a754a5de1b09f1d995d3063adaaeec335c). Viber returned v6 payout visibility: superuser alone was too broad. Calendar API now requires the verified named owner. Counts preserved for staff. Manual Paid replay, isolated historical addition and recovery, actual Drive refresh and 57-month Analytics comparison passed. Calendar 61 passed, bookings 500 passed/5 skipped. First unattended 07:15 run pending; require fresh paid-refresh.json, Scheduled invocation and Drive hashes. Account for daily Paid and hourly iCal at maintenance. No production or Stripe changes.

[QA](https://github.com/pzg8794/MLADIS/blob/d19d51fb0783e50f1fcc802c2be67d359bdb041c/docs/qa/ops.calendar.workspace.md) | [Calendar dictionary](https://github.com/pzg8794/MLADIS/blob/d19d51fb0783e50f1fcc802c2be67d359bdb041c/docs/architecture/booking-neuron/ops.calendar/index.json) | [Restricted receipt](https://drive.google.com/file/d/1b-Cg-pPKnCoHlQCUNHcbsw5w2JKcgmD1/view), SHA-256 53018c703af2babf184f6be471c7d665122a235e33047e75d9a1a256a752cd7e, 3204 bytes.

## December 16 - ops.calendar v6: reviewed history and property filters

[Canonical local 2aaf8b2](https://github.com/pzg8794/MLADIS/commit/2aaf8b241daf555eb826aeeb7047e74d5ff59f6c). Reconciled historical overlaps against Airbnb Messages and original-host Gmail. Canceled ranges no longer count as stays. Owner-only Paid by sent date, not gross revenue or proof of occupancy. Both quick rows select one stay, drawer retains multi-select. Local browser 1440/834/391 passed. Focused Django 59, frontend 22, bookings 498 passed/5 skipped. Daily 07:15 local device schedule ACTIVE; signed-in host required. Browser checkpoint replay unchanged; first scheduled tick pending. Production unchanged, Stripe HOLD.

[QA](https://github.com/pzg8794/MLADIS/blob/11e65b19a17a6ec4f8de53d1173e323adfe812e5/docs/qa/ops.calendar.workspace.md) | [Calendar dictionary](https://github.com/pzg8794/MLADIS/blob/11e65b19a17a6ec4f8de53d1173e323adfe812e5/docs/architecture/booking-neuron/ops.calendar/index.json) | [Restricted receipt](https://drive.google.com/file/d/14YPBiNdnXwh31yivb_2Cy5td57Uo5PcL/view), SHA-256 b4ab284002945898fec72a31cf9b31d01553f6907fcb1d654a285f4080e91d37, 4150 bytes.

## December 16 - ops.calendar v5: channel reconciliation and Analytics

[Canonical local 74e387f](https://github.com/pzg8794/MLADIS/commit/74e387fc91977613c0604c30626ee2b3a517e430) includes [channel projection](https://github.com/pzg8794/MLADIS/commit/85f90aac7a022bd9c4452ca5f5011d26855cd454). Calendar > Analytics combines dated Airbnb Paid evidence, explicit current Reserved imports and confirmed non-test direct bookings. No inventory write from history. Conflicts withheld; generic availability blocks and guest correspondence do not prove stays. Historical cutoff is manual, separate from hourly iCal. Verified month picker, filters, real refresh and data-driven record mix at nine widths. Django 53 focused, bookings 492 passed/5 skipped; frontend 20 passed. Production unchanged, Stripe HOLD.

[QA](https://github.com/pzg8794/MLADIS/blob/7624fdd1bdf76ebfdb4e2d18ce42c6d663f87016/docs/qa/ops.calendar.workspace.md) | [Calendar object](https://github.com/pzg8794/MLADIS/blob/7624fdd1bdf76ebfdb4e2d18ce42c6d663f87016/docs/architecture/booking-neuron/ops.calendar/index.json) | [Restricted receipt](https://drive.google.com/file/d/1eTGOHxk7IFSKISzXKZ4-vyQOOGuT5FGw/view), SHA-256 b05a8aab65feafdfca3377441420bbc0d7aefb5007e6cb4a1cb8539ff8ebef47, 2965 bytes.

## December 16 - ops.calendar v4: responsive controls and booking handoff

[Canonical local f139315](https://github.com/pzg8794/MLADIS/commit/f139315f1db606ce3e5893f43f3c85391fd6a5c9) includes [workspace corrections](https://github.com/pzg8794/MLADIS/commit/eb48a779e8301a20ee10a0b972ed78f088131f3c). Calendar, List, Rooms and Analytics checked at nine pane widths. Property choices, period and filter retention, room defaults, record navigation, distinct drafts, visible controls and accurate chart sizing. 18 frontend and 50 focused Django passes; broader bookings 489 passed/5 skipped. Disposable writes only for blocks and rates. Actual Update calendars 7/0/2 unavailable ranges, hourly job exit 0. Private captures verified before local updates; owner edits preserved. Production unchanged; Stripe HOLD.

[Guide](https://github.com/pzg8794/MLADIS/blob/fed7a6a9f56bce1b2457ab7d9bf0d523221fb2e8/docs/admin-business-calendar.md) | [QA](https://github.com/pzg8794/MLADIS/blob/fed7a6a9f56bce1b2457ab7d9bf0d523221fb2e8/docs/qa/ops.calendar.workspace.md) | [Object](https://github.com/pzg8794/MLADIS/blob/fed7a6a9f56bce1b2457ab7d9bf0d523221fb2e8/docs/architecture/booking-neuron/ops.calendar/index.json) | [Restricted receipt](https://drive.google.com/file/d/1VcqAjvkZD1jize_sAA5Q9Ywf2sac5rrI/view)

## December 16 - ops.calendar v3: three real feeds, Agent subscriptions and hourly refresh

Supersedes v2 missing-link status. [Canonical local 29b00f9](https://github.com/pzg8794/MLADIS/commit/29b00f9b8f1175dd81877ed4a7de8aa6b9cef934) connected all three Airbnb exports. Actual Update calendars and first hourly job run PASS. Every imported range matched an independent feed comparison, no duplicate blocks. Agent Google Calendar independently subscribes to the same feeds; the two readers never push to Airbnb. Host ID matching, token support, Darwin resolver fix, clearer prices and blocked dates. 50 focused Django and 15 frontend tests passed. Pause local calendar-refresh before maintenance. No production or Stripe change.

[Guide](https://github.com/pzg8794/MLADIS/blob/72c014e1386cee7f0b8dcd67874f5a2f93973ad5/docs/admin-business-calendar.md) | [QA](https://github.com/pzg8794/MLADIS/blob/72c014e1386cee7f0b8dcd67874f5a2f93973ad5/docs/qa/ops.calendar.workspace.md) | [Object](https://github.com/pzg8794/MLADIS/blob/72c014e1386cee7f0b8dcd67874f5a2f93973ad5/docs/architecture/booking-neuron/ops.calendar/index.json) | [Restricted receipt](https://drive.google.com/file/d/1o2PtZ86ALk29yjYmwqaKpbtniHWGB5Dc/view)


## December 16 - ops.calendar v2: local pricing and Drive verified; Airbnb links pending

Supersedes the v1 rate and mirroring gaps below. [ee53327](https://github.com/pzg8794/MLADIS/commit/ee5332738b526f43946d7d4a1992ef81269d972b) on canonical local only. G-101/G-102/G-All defaults $50/$50/$100; explicit pricing and daily overrides retained. Update calendars refreshes connected Airbnb listings in one action; per-listing connect, refresh and change in Settings. Simulated import PASS, actual link missing on all three: NOT TESTED against Airbnb. Connect privately, compare dates and repeat. Scoped automatic post-commit Drive mirror verified with a reversible override; collected/prepared checksums matched and mined remains references only. 47 focused, 486 passed/5 skipped bookings, 15 frontend tests; 1440/834/390 local. No production, migration or Stripe activity.

[Operator guide](https://github.com/pzg8794/MLADIS/blob/0a27b49d5fa9a5ffb13593b514155f9e02e7ad95/docs/admin-business-calendar.md) | [QA](https://github.com/pzg8794/MLADIS/blob/0a27b49d5fa9a5ffb13593b514155f9e02e7ad95/docs/qa/ops.calendar.workspace.md) | [Git dictionary](https://github.com/pzg8794/MLADIS/blob/0a27b49d5fa9a5ffb13593b514155f9e02e7ad95/docs/architecture/booking-neuron/ops.calendar/index.json) | [Protected receipt](https://drive.google.com/file/d/1fcwzPklOwmh9BAqh45nvgyQ9aYvtAprb/view)


## December 16 - Calendar restored on canonical local only

Supersedes the local incident HOLD below. **ops.calendar.navigation**, **ops.calendar.block** and **ops.calendar.price_override**: local PASS on [ffb00ef](https://github.com/pzg8794/MLADIS/commit/ffb00efde7221329350a3297f1c090eb53bc9113) with 0034. Signed-in API 200 and four workspace routes; 1440/834/390; mobile prefill. Local test block and override each created 201, removed 200, zero test records left. 14 isolated API tests passed. Verified both health URLs, served JS/CSS, preservation of previous rows and owner edits. 8001 already uses separate synthetic 0027 via runtime settings, not the checkout's default symlink; it stayed running. One-time owner-authorized non-root copy-first recovery, not native exclusion qualification. No production release or Stripe work.

[Calendar Git directory](https://github.com/pzg8794/MLADIS/tree/f5d41ed43db51f0e3400f153fe6c6ba448e79deb/docs/architecture/booking-neuron/ops.calendar) | [QA](https://github.com/pzg8794/MLADIS/blob/f5d41ed43db51f0e3400f153fe6c6ba448e79deb/docs/qa/ops.calendar.workspace.md) | [Protected Calendar](https://drive.google.com/drive/folders/11bvTYnq4YwShrQ0YSml5GeR_ik0ksxyf) | [Drive receipt](https://drive.google.com/file/d/1t_ffk3Wf38nz0YFYI1ejLxOpRni6DSgp/view?usp=drivesdk). Version 2026.12.16.1: collected source references, prepared restricted December snapshot, mined references only. Default nightly prices missing locally; no rollback over newer data. Shared exports historical, automatic mirroring off. Next: verify prices and authorize any refresh policy separately.

[Feature ledger](https://github.com/pzg8794/MLADIS/blob/58383449e9fc2997a82739e20cafb9197ecf9a6a/docs/qa/feature-verification-ledger.csv)

## December 16 - preserve both local sites; canonical recovery HOLD

**ops.release.code_only**: macOS granted an administrator right, then discarded it. Neither scoped probe returned a child UID. No reviewed native controller or continuous writer exclusion was established. Viber declined a process-only exception. No new maintenance backup, live migration, deployment, identity change or restart. Prior private archive rehashed.

**ops.calendar.navigation** remains FAIL locally; **ops.calendar.block** and **ops.calendar.price_override** remain BLOCKED. The owner confirmed the historical UI is intentional. Both local listeners have access to the same SQLite file through their default paths. Preserve both. In isolated Django checks, historical `3f15dc4` worked on 0027 but failed page and model insertion on both 0033 and 0034, even though the API returned 200. Matching baseline/0033 and target/0034 passed. Do not treat an old comparison server as an operational writer.

**Next:** verify a reviewed command-scoped identity mechanism and durable OS isolation for both process families. Review a separate, synthetic 0027 comparison dataset before reconnecting the older UI. No live permissions or symlink changed. [QA and evidence checksum](https://github.com/pzg8794/MLADIS/blob/9424f72352995c073489401392a457dfbd8e2729/docs/qa/ops.release.code_only.md). Production and Stripe unchanged.

## December 16 - calendar incident: local API FAIL; bounded tooling accepted

- **Actual local:** authenticated calendar month GET returned 500 after a logged worker replacement. The page shell and health checks alone conceal an application/schema mismatch: checkout `e19ed84` reads `reviewed_quote` on 0033. Do not rely on calendar availability or use this local instance for bookings until recovered. `ops.calendar.navigation` FAIL; `ops.calendar.block` and `ops.calendar.price_override` BLOCKED. No current production result inferred.
- **Reproduced:** historical `cb1b89e` API 200 versus current `e19ed84` API 500 on the same synthetic 0033 database. Target `ffb00ef` on isolated 0034 returned 200. No historical rollback authorized. Existing owner edits, index, local service files and historical private backup preserved.
- **ops.release.code_only**: Viber accepted verifier [bfe8251](https://github.com/pzg8794/MLADIS/commit/bfe82514e6333b17ffd0a7a99f2f8fa42cd0d708) and [6f361ec](https://github.com/pzg8794/MLADIS/commit/6f361ec1d5bebfdd6d3b4482e4d801cdeee748bf) for LOCAL DEV/TEST only. 59 focused + 6 integration cases passed (worker-executed). Fresh-process recovery before/after 0034 preserved original rows and newer quote; pristine backup-child imports went from 28 added paths to zero. [QA, exact hashes and recovery sequence](https://github.com/pzg8794/MLADIS/blob/5f1b239fa690bca9a6d891f463f331c060a02428/docs/qa/ops.release.code_only.md). Protected archive SHA-256 `5530809137593fc0c82685cdb05d00909152d59a5802ff78028bddef99218968`, byte and access readback verified.
- **Next:** supported human-controlled macOS administrator authentication and qualified native writer exclusion. Require exact staged source, fresh fenced backup, matched review, protected migration and actual worker/API verification before reopening. No ordinary restart, direct migration, fixture substitute or automatic admission. Local activation and 1440/834/390 actual checks BLOCKED. Production and Stripe HOLD.

## December 16 - bounded native maintenance implementation PARTIAL; calendar activation still BLOCKED

Existing features `ops.release.code_only`, `ops.calendar.navigation`, `ops.calendar.block`, `ops.calendar.price_override`. Accepted calendar application `ffb00efde7221329350a3297f1c090eb53bc9113` unchanged. [Exact partial tooling/QA](https://github.com/pzg8794/MLADIS/blob/57dd44d669da50d489f9e052b4753c84187ea8ee/docs/qa/ops.release.code_only.md), branch `codex/local-native-maintenance-20261216`; commits `13a16c3`, `319373c`, `57dd44d`. No application, schema, launcher or ordinary release behavior changed.

- **Implemented/tested primitives, NOT a live binding:** authenticated retained plan/boot/lease/original transaction proof; immutable evidence/move identities; Darwin no-overwrite same-inode relocation, fresh-process recovery, newer-data preservation and return-collision rejection; fixed transient-credential executor. No installer/live CLI, PF fallback or actual LocalBookingBinding wiring.
- **Tests:**48 distinct final-source cases PASS (28 primitive +20 runtime fixtures), no skips,0.372s under native network/write sandbox, Apple Python3.9.6. Same-UID rename/recovery executed; privileged credential assignment mocked, NOT native authority proof. Independent worker review's four draft defects were corrected; Viber source review accepted evidence/relocation and required strict integer inventory validation, now corrected with two regressions. Viber independently read exact57dd44d and closed the inventory correction ACCEPT; this is source-only acceptance, test execution remains worker-attested.
- **Installed runtime NOT qualified:** exact external framework package alias and distinct bundled/Homebrew SSL contexts rejected. One startup-only loader-remapping experiment exited0 but loaded original Homebrew binaries; negative trace retained, copied binaries removed. No false import/DYLD PASS or binary rewriting.
- **Actual local preserved:** HEAD`e19ed844a9a997e73755dc3f5c3a8acc731ed1f3`, original serving marker/schema0033, master7733/worker61586, owner/index fingerprint`e42a7c2865f51dc1201a030671638882d252d45b9e18555190098cbd57b18580`, checked0600 modes. Both health URLs returnedok. Prior private270742-byte archival backup rehash/modes verified; no new fenced backup claimed.
- **Concrete execution HOLD:** computer-control tool denies Terminal access; existing sudo requires administrator authentication. No bypass attempted. Viber acknowledged this is tool capability, NOT missing owner GO. A supported human-controlled native authentication route plus completed/qualified protected-runtime and actual admission/storage/process binding remain prerequisites.
- **Not performed:** migration, source activation, reload, identity/tag advance, actual post-activation1440/834/390 tests, production/provider/Stripe activity. Existing CSS-only calendar correction remains active; functional calendar remains BLOCKED on canonical local. No synthetic real-site records created.

Earliest unfinished stage: bounded native binding DEV/qualification, not another calendar feature or application test cycle. Preserve accepted source and existing backup; do not call isolated primitives actual website completion. Matching protected evidence and Viber Issue3 handoff retain exact final references.

## December 15 - calendar local activation authorized; exact profile verified; native authority still absent

Existing features `ops.release.code_only`, `ops.calendar.navigation`, `ops.calendar.block`, `ops.calendar.price_override`. Owner expressly authorizes local activation after backup; no new generic owner GO required. Application `ffb00efde7221329350a3297f1c090eb53bc9113` unchanged. [Updated QA/boundary](https://github.com/pzg8794/MLADIS/blob/cf853aefd25ce13985b1d7cd9be66fd1d3b2bd70/docs/qa/ops.calendar.workspace.md). Exact tooling [`76984325dfe1a47b4b25be2f444ae07c41282a0f`](https://github.com/pzg8794/MLADIS/blob/76984325dfe1a47b4b25be2f444ae07c41282a0f/docs/qa/ops.release.code_only.md#december-15---exact-calendar-profile-compatibility-native-authority-absent) extends existing `a90c0a3` on `codex/calendar-local-activation-20261215`; both remote SHAs and clean worktrees verified.

- **Bounded compatibility fixed:** original32673 stays default; only exact calendarffb00ef added. Retained plan/source/target/asset pins, private-readiness target and recovery work for that exact revision. Native-control/backup/journal/owner gates unchanged; no automatic source staging, normal writer admission or identity advancement.
- **Isolated verification:**24 distinct cases PASS: initial23-case native network/write-sandbox run178.598s, final focused3-case33.492s (two repeated). Actual calendar child exit after migration and independent recovery preserve newer synthetic records. Independent read-only source review found no material issue; not Viber acceptance. Accepted app tests reused, not rerun.
- **Fresh private archival backup:** `mladis-runtime-20261216T042308Z.tar.gz`,270742bytes,SHA256`1006b879bf3053a59502473982e8c8f06f1006fe4f8ff01e7fa490dbea84bb4f`; extracted integrityok, actualschema0033/absent reviewed_quote, empty media. Byte-equal config/identity and owner/staged/untracked recovery retained0700/0600. Raw backup remains owner-private locally, not shared QA; this is NOT a fenced maintenance receipt.
- **Concrete activation blocker:** recovered native adapter `5ae9c83` supplies abstract `NativeMaintenanceAuthority` only; its concrete same-UID HFS+ test fixture cannot establish actual host authority separation. Operator owns DB/replacement ancestry. `sudo -n -l` requires password. No real administrator-controlled storage/runtime/admission binding exists. Do not relabel a cooperative fence, stopping Gunicorn, or private readonly connection as the required global native control.
- **Actual local unchanged:** HEADe19ed84, markerrelease/2026.12.12-3/cb1b89e, master7733/worker61586, ownerfingerprint`e42a7c2865f51dc1201a030671638882d252d45b9e18555190098cbd57b18580` and checked600modes preserved. Both healthURLsok. No migrate/staging/reload/identity/tag/ACL/storage/account/service change. Post-activation desktop/tablet/mobile tests BLOCKED, not claimed from isolated evidence. No production/provider/Stripe activity.
- **Protected sanitized evidence:** [receipt](https://drive.google.com/file/d/1Qzlzyhk2I-dDzO_2dLeakxbinFGNdZjo/view),4370bytes,SHA256`929ec7ee0b14856a6959944ee58e7764e007949986421d437a9af42b9df089f9`; named-user access and complete byte readback verified before cleanup. No raw DB/config/owner patches in shared evidence.

Earliest unfinished step is a concrete native-administrator maintenance binding decision, not another application feature or generic release confirmation. Viber must identify the actual authority/host plan or explicitly review a changed maintenance contract and its risk. Worker has not silently weakened it. Production and Stripe HOLD.

## December 15 - calendar restored and isolated workflows verified; actual-local CSS repaired

Existing features `ops.calendar.navigation`, `ops.calendar.block`, `ops.calendar.price_override`; RESTORATION / DEFECT CORRECTION. Owner authorized reuse of existing clean calendar worktree and preserving canonical edits. Candidate [`ffb00efde7221329350a3297f1c090eb53bc9113`](https://github.com/pzg8794/MLADIS/commit/ffb00efde7221329350a3297f1c090eb53bc9113), branch `codex/calendar-operational-20261215`, remote SHA verified/clean. [Pinned QA and embedded desktop/tablet/mobile visuals](https://github.com/pzg8794/MLADIS/blob/ffb00efde7221329350a3297f1c090eb53bc9113/docs/qa/ops.calendar.workspace.md).

- **Actual canonical-local CSS PASS:** committed layout-only `e19ed844a9a997e73755dc3f5c3a8acc731ed1f3` fast-forwarded with umask077. 1440/834/390 bounded layout, no document overflow/console errors. Date grid no longer becomes an unbounded mobile stack. CSS served hash `3d01b4087775d4cf61ee26dcd2215c2c0afad3d4a3b34c93a43f2ea69a610359`; JS/backend unchanged. Owner fingerprint `e42a7c2865f51dc1201a030671638882d252d45b9e18555190098cbd57b18580`, checked modes0600, existing workers preserved.
- **Full isolated functionality PASS:** existing reservation form receives exact property/dates and creates NEW payment-free inquiry; blocks and nightly rates create/remove with retained errors, CSRF and model permissions. Shared G-101/G-102/combined inventory, checkout boundaries, no false availability from search, selected-room nightly status, deduplicated counts and truthful feed state. Removed fake hourly inventory and non-saving settings, not the surrounding approved design.
- **Executed:**55 focused backendPASS; final484 bookings discovered,479PASS/5 existing opt-in browser skips, zero errors/failures;14 frontendPASS; checkPASS/no migration drift; Django bundle buildPASS. Actual isolated Django UI exercised at1440/834/390 using regular manager and read-only staff; no JS console errors. Analytics was route/data-rendering smoke, not a complete metrics audit.
- **Actual full activation BLOCKED:** schema0033 versus pending0034 and existing native migration/recovery gate remain. No canonical backend reload, migration or functional JS activation. This is not full actual-site or production acceptance. No production/Stripe/agent POST/payment-provider activity.
- **Isolation incident disclosed:** initial default localhost test cookies signed owner out. Separate QA session/CSRF cookie names fixed isolation; normal existing Google sign-in restored owner, subsequently preserved across QA login/logout. No authentication-source/credential/account changes.
- **Protected evidence:** [archive](https://drive.google.com/file/d/1dbCbh1pU8mk-i8BIcBcoPi1chkhh7K6T/view),185707bytes,SHA256`0debc35e32482d16e8aaccb0c920b012647e24933dd092b9f5f707334ea4dc21`; sanitized logs/results and restricted actual-local screenshots, no real DB/env/owner patches/cookies. Existing protected binding retained; exact permission and byte readback before cleanup.

Earliest unfinished stage: independent candidate review and the already-open local activation/recovery gate. Reuse existing tooling, no generalized framework or permission widening. Production not deployed; Stripe HOLD.

## December 15 - exact local booking migration/recovery binding rehearsed; serving activation pending

Feature `ops.release.code_only`; accepted application `32673b077a4477a1fc88e60935cdd3237831a718` unchanged. Tooling [`a90c0a36608dcf923daf648f9f2e7bef837386b0`](https://github.com/pzg8794/MLADIS/commit/a90c0a36608dcf923daf648f9f2e7bef837386b0) on existing `review/migration-capable-release`, based on `42be1b1`; remote full SHA matched and worktree clean. [Exact binding, safeguards and reproduction](https://github.com/pzg8794/MLADIS/blob/a90c0a36608dcf923daf648f9f2e7bef837386b0/docs/qa/ops.release.code_only.md#december-15---exact-32673b0-local-staged-source-migration-binding).

- **Isolated execution PASS:** final native macOS network/write-sandbox binding21/21 (95.861s), existing migration21/21 (70.825s), existing release24 passed plus its opt-in real-Django case explicitly passed:25 unique release cases. Total67 unique executed cases, no unresolved skips. Syntax/whitespace checksPASS. Initial failures retained; unchanged458 application tests/SMTP/UI evidence reused, not repeated.
- **Implemented:** separate exact staged-source and original serving identities; pin owner/index/HEAD/source/modes/interpreter/DB inode; exact0034 migration; real private read-only Django readiness and paired assets; unique protected backup captures; fresh-process and delayed recovery preserve newer rows/media. Reject unsafe backup paths, altered evidence, active writers, source/identity drift and substituted DB.
- **Recovery truth:** no approved schema-compatible historical rollback; explicit rollback rejects without mutation. Recovery converges to exact accepted target, never restores old DB/media. Private completion records `PRIVATE_READY_SERVING_NOT_VERIFIED`, leaves original marker/journal/fence intact, and never reopens normal writers.
- **Not actual activation:** cooperative fixture fence does not qualify native actual-host writer exclusion. Minimum next gate is exact native-control binding plus reviewed real serving-process/bundle finalization; no generalized framework, account provisioning or unsafe migrate/restart. Independent worker source review found no remaining concrete defect; Viber acceptance not assumed.
- **Preservation:** canonical HEAD098d716, owner fingerprint`e42a7c2865f51dc1201a030671638882d252d45b9e18555190098cbd57b18580`, master7733/worker61586 unchanged; both local health URLsok. No canonical source/schema/config/permission/service change. Necessary earlier private backup retained.
- **Protected evidence:** [archive](https://drive.google.com/file/d/1HAdNUu-1WAP2CnMLB8pO6cZ-iYiejfRs/view),8448bytes,SHA256`a4c3cc900582f133257e202c966974974ac0078c38d1226b9651f1446416ab99`; sanitized logs/results/review only, no real DB/env/owner patches. Five named grants/no broad access; full byte readback required before cleanup. Same Git/Drive feature identity and master, not a competing tracker.

Canonical activation remains technically HOLD; production not contacted/deployed. Stripe HOLD. No new tag/provider activity.


## December 15 - local activation authorized; private backup complete; technical preflight HOLD

Existing features `checkout.quote.handoff`, `notifications.customer.authorization`, `notifications.ops.authorization`, `ops.release.code_only`. Owner authorized canonical-local activation after backup; no further generic owner release confirmation is needed. Production and Stripe remain HOLD. [Exact preflight/backup record](https://github.com/pzg8794/MLADIS/blob/098d7166d5598299673a0264e253c4ea8b33576c/docs/qa/checkout.quote.handoff.customer_release.md#owner-authorized-canonical-local-activation-backup-complete-preflight-hold), docs `098d7166d5598299673a0264e253c4ea8b33576c`; application `32673b0` unchanged.

Private online backup `mladis-runtime-20261215T210439Z.tar.gz`:270661bytes,SHA256`e18f5954fabd02be56c4ce6833019d8e33c26bedc3bbe90025fa6025dd39b3af`; extracted SQLite integrity`ok`, actual last migration0033,0034NOT_APPLIED. Canonical media directory absent,zero media files. Private env/identity copies byte-equal; exact source,owner-work/staged patches and untracked owner files retained0700/0600 locally. No raw backup/secrets in five-user QA storage and no off-machine copy claimed. Online snapshot is NOT a fenced maintenance backup.

**Activation BLOCKED by demonstrated existing technical gates:** canonical checkout has preserved staged/unstaged owner edits and is not the clean pinned release source required by contract; clean tooling42be1b140b2dff8ea6fbc08b2d45877712fd22f4 matches origin but explicitly contains rehearsal-only migration engine and no concrete live writer controller/native-macOS32673b0 activation/recovery binding. Its retained writer fence and schema-compatible fallback requirements cannot be satisfied by an ad-hoc migrate/restart. Runtime-only startup skips migration; ordinary setup provisions accounts. Neither invoked. No new worktree/reset/stash/clean.

Canonical marker remains release/2026.12.12-3/cb1b89e; master7733/worker61586 canonical cwd confirmed, no pending journal/stash. No application/schema/runtime/service/permission change,new tag,production access or provider call. Actual post-activation booking flow NOT_TESTED; prior458/458 and actual SMTP8-message evidence reused. Site kept running. Next bounded prerequisite: exact local migration/recovery compatibility and clean-source resolution under existing architecture; obtain specific permission before any necessary host storage/privilege changes. No generalized infrastructure prototype or additional app development.

## December 15 - local SMTP and both receipt paths verified; no deployment

Existing features `notifications.customer.authorization`, `notifications.ops.authorization`, `checkout.quote.handoff`. [Exact delivery QA](https://github.com/pzg8794/MLADIS/blob/be6c41fa237074a83cc3b2df88ec189deeafe92e/docs/qa/checkout.quote.handoff.customer_release.md#successful-replacement-credential-and-actual-inbox-verification), docs revision `be6c41fa237074a83cc3b2df88ec189deeafe92e`; application `32673b0` is unchanged.

- **Local SMTP PASS:** owner-generated replacement saved through existing configurator, TLS authentication passed before Google dialog closed. Canonical private `.env` stayed0600; only EMAIL_BACKEND/EMAIL_HOST/EMAIL_HOST_PASSWORD/BOOKING_INQUIRY_RECIPIENTS changed. Non-mail settings and original recipients preserved; agent business recipient added. No secrets in Git/QA.
- **Actual inbox PASS:** run `MLADIS-SMTP-20261215-00521C`, eight distinct application-generated messages had Inbox labels: guest/business inquiry, stay receipt, deposit receipt and invoice. Opened receipt To headers proved agent inbox versus owned guest plus alias; one physical mailbox, not unrelated-domain deliverability. All eight marked read/archived, not deleted. No real customer or charge.
- **Regression PASS:** inquiry created no payment objects; duplicate stay/deposit receipt calls sent nothing further; three focused testsPASS, checkPASS/no drift, provider configuration-only contractPASS (PayPal missing warning; existing Stripe live-mode key never invoked), local/tunnel runtime contractPASS. Prior458/458 full suite and1440/834/390 isolated browser evidence reused, not unnecessarily rerun.
- **NOT ACTIVATED:** normal canonical worker was not restarted and still has its prior process-loaded mail settings; accepted schema0034/application activation remains pending. Production configuration/data/workers unchanged. Do not label these serving or real-payment PASS. Stripe HOLD, external checkoutNOT_TESTED, no deployment.
- **Remaining gate:** existing qualified full-release migration/live binding, safe normal-local activation and later production SMTP config/verification, fresh maintenance backups and the existing provider-test authorization boundary. Do not bypass with a restart or provisioning installer. Initial worker transfer failure and pre-send request_key harness error retained in evidence; only task harness/docs changed this increment.

## December 15 - SMTP credential setup follow-up; no activation

Existing features `notifications.customer.authorization` and `notifications.ops.authorization`, composed with `checkout.quote.handoff`. [Exact no-change QA follow-up](https://github.com/pzg8794/MLADIS/blob/ab06980d621ea889634e681840c2ee9a6dd694da/docs/qa/checkout.quote.handoff.customer_release.md#smtp-credential-setup-follow-up), revision `ab06980d621ea889634e681840c2ee9a6dd694da`; application `32673b0` and accepted 458/458 isolated booking results are unchanged and reused.

Owner completed agent Google verification and generated an app-specific SMTP credential. The one-use private save was rejected before any configuration write; the worker then prematurely closed Google's one-time credential dialog. The value was not saved. This execution failure is not SMTP success. Canonical `.env` is byte-identical to its pre-attempt state and remains 0600; production/runtime/schema/permissions are unchanged; local health returned `ok`. No new mail or financial-provider calls were made.

A corrected task-only transfer passed one disposable fixture test: valid exact-host/one-use CSRF setup accepted, wrong Host/CSRF rejected, non-mail settings and 0600 preserved. This is not inbox delivery evidence. Notification CSV statuses remain FAIL/BLOCKED, not promoted. Next: obtain a replacement generated value, save/verify it before closing the dialog, then allowlisted application-generated guest/business delivery and actual inbox checks. No account reprovisioning. Keep credentials out of Git and shared QA storage. Stripe HOLD; no deployment. Full-site acceptance remains outstanding.

## December 15 - customer workflow recovered; delivery and release remain blocked

Existing features `account.authentication.trust`, `checkout.quote.handoff`, `checkout.receipt.cancellation_state`, `checkout.reservation.confirmation_consistency` and `ops.payments.workspace.receipt_navigation`. The earlier email-ownership label is a scoped alias of the existing authentication trust feature, not a parallel tracker.

Application `32673b077a4477a1fc88e60935cdd3237831a718` includes ownership fix `df10f09` and the minimum accepted `e071147` quote/payment/receipt recovery, preserving restored public design, current staff entry/sidebar, inventory and owner edits. [Pinned implementation/limits](https://github.com/pzg8794/MLADIS/blob/fcf254ea5e5ed1084aa71437b2893315b834e94f/docs/qa/checkout.quote.handoff.customer_release.md); [actual isolated desktop/tablet/mobile visuals](https://github.com/pzg8794/MLADIS/blob/fcf254ea5e5ed1084aa71437b2893315b834e94f/docs/qa/evidence/customer-booking-release-2026-12-15/README.md).

| Customer workflow item | Current verified disposition |
| --- | --- |
| Signup/email ownership/sign-in/logout | PASS in isolated actual Django browser,1440/834/390; normal canonical activation pending |
| Payment-free inquiry and customer context | PASS in isolated actual browser and DB assertions |
| Regular manager issues frozen reviewed quote | PASS through current workspace action; scoped staff-tablet wrapping corrected |
| Guest reviews/accepts current terms before checkout | PASS at all three widths |
| Stale/canceled/duplicate/terminal payment guards and honest receipt states | PASS in isolated regressions; no real provider transaction |
| Guest and MLADIS actual receipt delivery | FAIL/BLOCKED: production SMTP TLS reached, connection closed during authentication; owned agent inbox has no matching QA messages |
| External provider checkout | NOT TESTED/HOLD; Stripe remains HOLD |
| Production archival backup | VERIFIED online SQLite/media snapshot plus private config/identity recovery copies; not a fenced release backup |
| Canonical-local/production activation | NOT PERFORMED; full site NOT ACCEPTED |

**Final verification:**458/458 bookings tests PASS, zero skips,100.815s with all five browser opt-ins;106 targeted payment/quote/receipt regressions PASS;10 frontend domain tests PASS; Django checkPASS/no migration drift; Django buildPASS. First full run's immediate sidebar focus assertion failed; asynchronous focus wait preserved the assertion, focused rerun and final full run passed. Private failure evidence retained. JS `8989cd68f0cfbc9f7a8434ead0fb9e11590bca1f6fd7a7e2c914f64a25cade8e`; CSS `5957411d36180c9fc124ae6280a904d0ade291703c11d445d056c3fcd167c42f`.

Production snapshot `20261215T193628Z`,10,667,974bytes,SHA256 `68ed5aa3be2b405ef3f67282c3df55231797c1e21b207af911e8e07a419c58b5`, SQLite integrityOK, private0700/0600. Raw DB/media/config remain only in restricted VM backup storage; QA records hold sanitized metadata. Normal writers remained active, so fresh qualified maintenance backups are still required immediately before activation. No source/service/scheduler/data replacement, credentials changed, new release tag or deployment. Current local/tunnel healthPASS; no new schema/worker activation. Existing owner edits unchanged.

**Earliest unfinished gate:**restore/verify actual SMTP delivery, resolve the existing test-provider authorization boundary, then complete the existing full-release migration/live binding and clean release source. Do not run the standard installer's provisioning/scheduler stages as a shortcut. Owner production replacement authorization is conditional and is not being requested again. No actual customer or financial transaction occurred.


## December 15 - customer release scope; email ownership corrected locally

Owner now authorizes the complete customer account/sign-in/booking/guest-and-business-receipt journey, followed by a verified backed-up full application release. This supersedes the prior sidebar-only payload restriction, not production data preservation or Stripe HOLD.

First bounded correction under existing feature `account.authentication.trust`: application `df10f09cfde26e081f7cce156f10b4b275bd594b`; [exact QA](https://github.com/pzg8794/MLADIS/blob/df10f09cfde26e081f7cce156f10b4b275bd594b/docs/qa/account.authentication.email_ownership.md). Reproduced typed-email privilege escalation and historical guest-record theft; centralized verified ownership, allauth confirmation, duplicate-email rejection and guarded inquiry/payment access now close those paths. Independent source review identified and corrected future-profile and conflicting-profile variants. No schema/provider/origin change.

**Verification:** 13 identity regressions PASS; final bookings 396 discovered, 392 executed PASS, 4 opt-in browser skips; separately enabled actual Django browser signup/confirmation/logout/sign-in PASS at1440/834/390, no page JS errors; sign-in contract15PASS, checkPASS, migration driftNONE. Browser email is a file transport, not proof of inbox delivery or Google/Meta token exchange. Production and canonical-local activation NOT PERFORMED. Existing owner changes/modes preserved.

**Active next stage:** recover the minimum previously accepted reviewed-quote, payment-authorization and honest-receipt dependency set from `e071147` without rolling back restored design, current staff-entry, inventory or this auth correction. Current checkout lacks those accepted workflows. Actual agent mailbox access verified; local mail is console-only, production has existing SMTP, so both-inbox delivery remains NOT TESTED. No real charge, reservation, customer mail, production mutation, backup or deployment. Qualified full-release migration/live binding and clean release source remain outstanding. [Viber progress handoff](https://github.com/pzg8794/Viber/issues/3#issuecomment-7746468551). This is partial local verification, NOT whole-site acceptance.


## December 15 - sidebar accepted; sidebar-only deployment preflight BLOCKED

Feature `ops.navigation.sidebar`. Owner accepted the actual local result and authorized ONLY its deployment; permission is already given. Local sidebar app `6889f5261b6cb5fbff290875b2f9e4ea00fa7bee`; [exact preflight receipt](https://github.com/pzg8794/MLADIS/blob/9671e12fe8c7f8440cf8fb18c70268a9da3cf38e/docs/qa/ops.navigation.sidebar.md#sidebar-only-release-preflight). Read-only strict existing SSH established production `release/2026.12.12-3` / `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`, service active/public health OK. Cloud API permission failure was worked around through existing trusted transport without new credentials or configuration.

**Concrete release gate:** current local compiled bundles also include unrelated unreleased public/ratings, booking and sign-in changes. The documented pinned code-only pipeline has no sidebar profile for the mixed base template plus paired JS/CSS payload on that actual baseline. Standard whole-app deployment/provisioning and copying current full bundles were NOT attempted. No new tag, runtime backup, service change or deployment; production untouched. Existing local35-test evidence retained, not rerun or represented as live acceptance. Production sidebar100%-zoom verification and release parity are BLOCKED/NOT TESTED.

Earliest incomplete stage: isolate a sidebar-only candidate from the verified production baseline and qualify its exact existing-runner template/asset profile with forward/rollback/recovery evidence. No application redesign or new framework. Viber receives the bounded technical-path request; owner deployment authorization is NOT being requested again. Same Git/Drive master/ledger/evidence binding updated. Local owner acceptance PASS; Stripe HOLD.

## December 15 - normal-zoom sidebar corruption restored

Same feature `ops.navigation.sidebar`, application `6889f5261b6cb5fbff290875b2f9e4ea00fa7bee`; [pinned before/after QA](https://github.com/pzg8794/MLADIS/blob/d64137c15c619cf00bb8eab8e051e0b1e7c699c6/docs/qa/ops.navigation.sidebar.md#normal-zoom-and-short-height-layout-correction). Owner reported the menu only worked at67% zoom. Reproduced actual corruption: legacy921-1180px rule supplied four columns to the248px overlay; narrower legacy layout capped nav at58vh and hid its scrollbar. Explicit single-column content-sized rows, flex sidebar/full remaining-height navigation and thin scrollbar restore readability without shrinking text. Shared CSS/generated CSS only; JS/domain/auth/nav definitions unchanged.

New readable-row assertion FAILED before repair; final35 targeted tests PASS/zero skips/44.509s. Four routes x six normal100%-zoom Chromium viewport sizes (1440x900,1100x700,1001x700,834x700,390x640,834x480), plus touch. Every label readable, real wheel scroll reaches/hit-tests last item, keyboard/hover/leave and booking regressions PASS. Actual Codex Admin1100x700 and visible New reservation1001x700 PASS single-column/last-item wheel scroll, no errors; these actual-pane checks used temporary CSS viewport emulation under retained zoom, not a claimed toolbar zoom reset. All overrides cleared. Verified local worker reload/health/runtime contract and CSS served hash `33ad0464d6d66de49cefdefb9796e1cf86ee97eeed95a51f2eb627e785d6a2f0`; JS unchanged. Owner edits/modes preserved; same protected Drive evidence binding updated and task cache cleaned. Local owner review pending, production NOT DEPLOYED/NOT TESTED, Stripe HOLD.

## December 15 - Codex-pane sidebar hover target corrected

Feature `ops.navigation.sidebar`, same bounded restoration. Owner correctly identified a second problem: the CURRENT Admin page's hover strip was only14px wide; actual Codex hover at x=28 did not open it. The earlier historical-tab correction did not resolve this reachability issue. Application `10a86cc45ccdb56944d1923bc842be424282f3c6`; [pinned QA and visual evidence](https://github.com/pzg8794/MLADIS/blob/cdd5327b8a494b55c784a2912c14dff908148994/docs/qa/ops.navigation.sidebar.md#codex-pane-inset-target-correction). Shared CSS now uses32px and z-index59, beneath the commandbar, preserving button clicks; JavaScript/domain/auth/nav definitions unchanged.

**Verification:** reproduced failing inset-target assertion before the fix, then35 targeted tests PASS/zero skips/28.530s, with all three browser opt-ins. Four current routes (Admin, Reservations, New reservation, Properties) at1440/834/390 plus touch; x=28 open/leave-close, header/field hit targets, keyboard/Escape, no movement/overflow/JS errors, and booking workflows PASS. Django check/build PASS. Actual Codex Admin PASS at measured1440/835/390, plus current New reservation x=28 PASS. Existing canonical worker reloaded; both health URLs/runtime contract PASS. CSS hash `8b35403ae4425816eb55e0d4b6445461a20ae7f46d737e63a5f50464a1d95d0d`; JS unchanged. Original0600 modes and owner edits/staging preserved. Local owner review pending; no production deployment/testing or Stripe activity. Protected evidence uses the same existing feature binding; task cache is removed after verified retention.

### December 15 - current reservation tabs verified after owner follow-up

Feature `ops.navigation.sidebar`; no new application change. The selected Reservations tab was still the historical port8001 comparison, while the current new form at port8000 already had the correction. Reused that Reservations tab for the actual current port8000 route and verified hover-open/pointer-leave-close on both Reservations and New reservation in the Codex pane. The current New reservation link resolves to the new operational form. Canonical runtime cwd and served JS/CSS hashes match `fe05bd2`; no new login, record, rebuild, restart or deployment. Both current review pages left open; historical repository/runtime and owner work preserved. Owner acceptance remains pending; production NOT DEPLOYED/NOT TESTED. Stripe HOLD. [Follow-up QA](https://github.com/pzg8794/MLADIS/blob/codex/restore-original-rating-cards/docs/qa/ops.navigation.sidebar.md#owner-tab-follow-up-december-15-at-1235-est).

## December 15 - shared sidebar hover restored locally

Feature `ops.navigation.sidebar`, restoration / interaction correction. Application `fe05bd2441ed48519698151a451126e19726e417`; [pinned QA and open/closed visuals](https://github.com/pzg8794/MLADIS/blob/ae24a221de84295dfb8d43ba47f51f0617c96102/docs/qa/ops.navigation.sidebar.md). Owner requested hover-open/pointer-leave-close, not a pinned menu or an always-visible mobile header.

Both existing console renderers now use the fixed off-canvas overlay at all widths. Missing edge-leave handling, pointer focus/pinning and body-focus Escape were corrected; keyboard/Tab/Escape and touch/outside dismissal remain functional. Navigation definitions/routes and booking/auth/domain/data contracts unchanged. No redesign or new infrastructure.

**Final verification:** 382 bookings tests PASS, zero skips, with all three browser suites enabled in the same run. Navigation checks cover React and server-rendered pages at1440/834/390 plus touch fallback; no content shift, clipped fields, overflow or JS errors. Initial body-focus Escape failure was recorded and corrected before the successful full rerun. Django check and Django bundle build PASS. Actual owner tab's old pinned state was observed before refresh; actual local hover-open/pointer-leave-close passed at1440/834/~390, with original session/empty form preserved. Source/served JS and CSS match. Existing owner changes/staging/0600 modes retained. Local worker reload only, formal release marker unchanged; production NOT DEPLOYED/NOT TESTED, Stripe HOLD. Same-feature Git/Drive records and Viber handoff maintained; disposable evidence cache removed after retention. Piter actual acceptance pending.

## December 15 - inherited staff reservation-entry form locally operational

Feature `ops.reservations.workspace`, same booking-entry increment. Piter accepted design `0ddf2f1` and authorized local implementation and testing, **no deployment**. Application `35d7dabe2a01d7a8bf1cc1c754ce6e4cf8cf08b0`; [revision-pinned QA and embedded screenshots](https://github.com/pzg8794/MLADIS/blob/8c5fd4f8f04454667cdaaf71664a22788526d1ab/docs/qa/ops.reservations.workspace.md).

**Implemented:** New reservation now opens `/ops/reservations/new/` inside the shared MLADIS console. `OpsReservationCreateForm` inherits existing validation; `StaffReservationRequestService` specializes the existing request service context. Existing BookingInquiry/CustomerProfile/BookableItem relationships, pricing preparation, availability/combined-inventory rules and private object-lake audit writer are reused. The operator is the actor, never silently the guest. No new table/migration/storage system, duplicated booking/payment state, or guest-learning/marketing conversion. MVC/class-schema and relationship mapping recorded with the feature.

**Real workflow:** properties/capacities supplied by authoritative records; availability check and submission recheck; retained-value server errors and busy recovery; NEW request creation; redirect to selected record/reference with a genuine success notice. Active staff plus model add permission and CSRF enforced. Overposted system/financial/ownership fields cannot mutate them. No confirmation, financial object/provider action or guest notification occurs at request entry. Existing Edit admin is preserved, not represented as modernized by this increment.

**Verification:** 15 new backend tests PASS; full bookings 380 discovered / 378 PASS / 2 opt-in browser suites skipped by default, both separately executed PASS at 1440/834/390. Existing 5 frontend domain tests PASS; Django check PASS; migration drift NONE; Django build PASS. Actual canonical local read-only form/link verification PASS at 1440/834/~390 with existing Piter Codex session, real property options and blank guest defaults; no real reservation submitted. Served JS `8cc16c2111824c16eda48900a85a587e08cce63c17502116526b93136fa05337`, CSS `ea8c7743cd50d357e4c535c3000e975919e3091d248b1695e2f096d15c57394e` match committed bundle. Original file modes/owner edits preserved, both local health URLs PASS. Formal release marker unchanged.

**Current state:** LOCAL IMPLEMENTED / VERIFIED, awaiting Piter's actual operational review. Production NOT DEPLOYED / NOT TESTED; Stripe HOLD. Git/Drive same-feature records updated and Viber informed, not an additional approval gate. Isolated synthetic resources and obsolete static preview are removed after evidence retention; canonical runtime and actual form remain open. This is not whole-site/financial-lifecycle acceptance.

## December 15 - booking-entry form design review (historical; implemented locally above)

Feature `ops.reservations.workspace`, same booking-entry subtask. Piter identified that **New reservation still opens the legacy Django admin form**. The previous workspace functional tests do not approve that form's design or establish that the modern entry workflow is complete.

[Responsive visual proposal, exact revision `0ddf2f1`](https://github.com/pzg8794/MLADIS/blob/0ddf2f1d8d9e1ec737f197a3957970bb239561dd/docs/design/reservation-create/README.md) is **DESIGN REVIEW ONLY**. It follows the existing console style after checking the Downloads recovery index, verified design export, and existing calendar hold dialog. No dedicated existing guest reservation-entry design was recovered. Guest/stay details, inline retained-value errors, combined-stay summary and clear payment-free NEW-request state are shown. Internal financial, audit, delivery and analytics fields are excluded. Intended implementation: staff specialization of `BookingInquiryForm`, existing domain/service reuse, existing permissions/CSRF and confirmation protection; operator must not be linked as the guest.

**Browser design checks PASS:** 1440/834/~390 CSS px; no horizontal overflow, broken logo or console errors. Invalid guest capacity preserves entries; combined 14-guest summary works; submit opens only a non-saving preview dialog. These are not application/E2E reservation tests. App payload, canonical local, database, bundle, permissions, owner edits and production are unchanged. Existing application baseline remains `6451107` / `bd219df`; Stripe HOLD. Viber informed; **Piter visual acceptance is the next gate before local application DEV**. Downloads recovery cache removed after use; only the review artifact and necessary owner-review page retained.

## December 15 - Reservations workspace operational correction

Feature `ops.reservations.workspace`. Application `bd219df900c2c8856b8cfc7bc221a048dd338c3a`; visual QA `64511072e863ba6b61911bf956c282be970647a3` on the existing restoration branch. Owner asked to make Reservations operational and open it in the Codex pane. The original layout and shared domain objects remain; no dashboard redesign or new reservation subsystem.

**Implemented and isolated end-to-end PASS:** create and edit through existing Django admin, review/confirm/cancel with explicit confirmation, collision HTTP409 and unchanged rejected state, stale-command rejection and lost-response retry, search/listing/channel/status/active-hold filters, selection and detail tabs, useful pagination, filtered reservation CSV with safe escaping, refresh and failed-load retry. Regular staff (not superuser) with explicit model permissions executed the workflow. No provider calls, customer communication or new payment/deposit holds. Authorizations are distinct from captured payments; unknown countries/imported amounts/guest counts/document versions are not invented; generated messages and fictitious capture schedules are removed. Imported records are not assumed confirmed/completed.

**Verification:** 16 focused backend + 5 frontend-domain tests PASS; full bookings suite 364 discovered, 363 PASS, one opt-in browser test skipped in the default run and then explicitly executed PASS. Actual Django-served browser flows passed at 1440/834/390. Visual inspection caught mobile focus clipping missed by scroll-width-only checks; corrected and both-edge geometry asserted. Original overlay navigation retained with Close/Escape. Django check PASS, migration drift NONE, Django frontend build PASS. Independent source review found three edge cases (retry/currency/view permission), corrected and read back; test execution remains worker-executed.

**Actual canonical local:** existing Piter tab reloaded to the new bundle; read-only checks passed at all three widths, genuine records retained, no generated reply and no console errors. Served JS/CSS hashes match committed artifacts. No mutation of existing local records. Existing owner edits/staging and historical comparison preserved; temporary fixture resources removed after evidence retention. [Full QA and embedded public-safe synthetic screenshots](https://github.com/pzg8794/MLADIS/blob/64511072e863ba6b61911bf956c282be970647a3/docs/qa/ops.reservations.workspace.md).

**State:** LOCAL OWNER REVIEW, not whole-site or financial-lifecycle acceptance. Production NOT DEPLOYED / NOT TESTED; formal release marker unchanged. Reviewed quotes, external payment/settlement and outbound communications remain separate tracked workflows. Stripe HOLD. Viber informed; no extra approval gate. [Restricted same-feature evidence](https://drive.google.com/file/d/1Qyj-wxHozEVXRvV08dQkx47kymKlwySa/view), 314,899 bytes, SHA-256 `e0e5e52617d7918ab3bbd2e73ee7075fb1a978df487da4bfbc467496fe12fc67`; existing five named-user grants, no broad access. Next: Piter reviews the actual local Reservations workspace; deploy only on separate authorization through the existing release process.

## December 15 - local sign-in return correction

Feature `account.authentication.login_redirect`; exact application `a5bc50af6e8f2ed938ceca41e63ccd089f1575a2` (parent `7073290`). Owner reported Google authentication succeeds but the sign-in form remains. Reproduced authenticated GET `/accounts/login/` showing the form. Existing Django LoginView now redirects authenticated users and the default successful-login target is Home; explicit safe account/reservation return paths and CSRF remain intact. No provider/callback/credential, frontend, account, data, or booking-flow changes.

**Actual canonical-local PASS:** existing Codex tab redirected from the previously stuck login screen to Home with Account/Sign out visible; explicit account return retained the signed-in session. Shared local server gracefully reloaded; both local health URLs and loopback bind passed. **15 sign-in contract + 347 bookings tests PASS**, Django check PASS, migration drift NONE. First full disposable run lacked static manifest; existing assets were collected inside the fixture and the next full run passed without app changes. Google allauth completion used a synthetic account with network disabled; a fresh real Google provider token round trip is NOT TESTED. Production NOT DEPLOYED / NOT TESTED, prior formal release marker and Stripe HOLD unchanged. Owner changes/staging preserved by exact diff fingerprint; task fixture artifacts removed after use. [Exact QA](https://github.com/pzg8794/MLADIS/blob/a5bc50af6e8f2ed938ceca41e63ccd089f1575a2/docs/qa/account.authentication.login_redirect.md). Viber informed only; no new approval gate or admin redesign.

## December 15 - Drive-only backup clarification

Owner clarified that backups and non-current resources belong in Drive, not in permanent local copies. The existing owner-only recovery archive `MLADIS-RETENTION-20261215-1` was reverified unchanged: 313,040,694 bytes, SHA-256 `673db953456fba138614713f2b4af67600c5bb137179207d5e3636764ab759ac`. Its private manifest was fetched on demand, checked against its recorded SHA and used to verify the remaining exact local sources before removal; the previous full remote readback/member verification remains valid for the unchanged archive. No redundant large archive was uploaded.

Additional offload: **55 files / 62,304,487 logical bytes** (53 remaining design-reference/local Google shortcut files and two archived runtime snapshots). Cumulative offload: **9,967 files/links / 397,447,542 logical bytes**. All 227 original Downloads inputs are now offloaded. Actual native Google documents remain in Drive; only their local shortcut copies were removed. The two local archive files have exact recoverable members/hashes in the protected archive; no active release journal or open backup/reference handle was observed.

**Current local policy:** Downloads contains only its private README/index. The runtime-backup directory contains only a small recovery pointer, not archives. Fetch specific canonical references only when the current task needs them and remove the task copy after use. Materialize local backups only for an active authorized transaction, then verify Drive retention and remove them when that transaction is closed. A future release must obtain its own fresh valid backup; this cleanup does not waive that requirement or restore stale DB data.

Protected Git sources, owner edits, configured credentials/live DB and both running current/historical environments remain local. App remains `7073290`; production/deployment and Stripe are unchanged. The existing private receipt was updated in place. [Current retention process](../dev/local-resource-retention.md). This checkpoint supersedes the earlier temporary decision to retain reference collections and two archive files locally; earlier evidence remains historical.


## December 15 - verified local resource retention

Operational support only; no application feature or production release is counted by this cleanup. Owner requested Git/Drive backup and minimal local retention. Backup ID `MLADIS-RETENTION-20261215-1`: **313,040,694 bytes**, SHA-256 `673db953456fba138614713f2b4af67600c5bb137179207d5e3636764ab759ac`. Existing owner-only vault and uploaded file permissions verified; full remote readback and **10,564 archive entries** verified before deletion. Self-contained Git bundle: **198 refs**, including active HEAD/worktree heads; bundle and strict dry-run pack validation passed. Uncommitted staged/unstaged patches and untracked source are private recovery data, not public Git content. Fresh local SQLite Backup API snapshot passed integrity; no production DB backup is claimed.

Removed **9,912 exact files/symlinks**, **335,143,055 logical bytes**: 174 offloaded Downloads files, 19 advertising-review files, 83 zero-byte remnants from a damaged non-Git recovery copy, 9,626 inactive marketing dependency files/links, and 10 superseded runtime archives/receipts. This was an explicit hash-verified list, not age/name-based deletion. No Git repository or Git metadata deleted; all working state/remotes retained. Filesystem free space can differ from logical counts because of APFS and other activity.

Retained: active canonical and historical comparison sources/services/tabs, linked marketing source worktree, current environment dependencies, configured local credentials, 53 active admin-reference/shortcut files, fresh local runtime snapshot and immediate pre-restoration rollback backup. Downloads now has a small private recovery index/README and the active design references. Previous inactive dependency bytes remain recoverable; normal reinstall uses the same Git lockfile.

[Canonical fetch-verify-use-retire procedure](../dev/local-resource-retention.md). Prefer the individual canonical artifact from the existing registry; use a private task cache and verify version/hash, publish/read back authorized outputs, then remove task copies. The protected recovery manifest maps original paths to exact archive members; private URLs/filenames are not published here. Current app remains `7073290`; production/release and Stripe state are unchanged. Existing owner edits were preserved. Viber informed; no extra approval gate.


## December 15 - parallel admin comparison and release preflight

Owner approved deployment of restoration `707329021c7264865d0b3534a5ce27cd3325c2b6`, then requested old/current admin versions in parallel to assess removed accepted designs. **Both now run and are open in the Codex pane:** current http://127.0.0.1:8000/ops/admin/ (existing Piter session preserved), historical http://127.0.0.1:8001/ops/admin/ (`3f15dc4`, separate synthetic account/session, prominent read-only fixture label). The existing clean historical repository was reused without editing it. Isolated migrations/account setup touched only a new disposable fixture DB. Browser observed both admin pages and historical 'Connected to MLADIS' metrics; no conclusion that all admin features are verified or repaired. API/business POST was rejected with HTTP405; backend external sockets/DNS denied, mail in memory, keys absent, data-lake sync disabled. No real customer data or credentials copied. Canonical health/tunnel passed and owner-diff fingerprint remained unchanged.

**Production deployment has NOT occurred.** Read-only pinned SSH verified production release `release/2026.12.12-3` / `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`, active Gunicorn, active existing payment timer and no pending release journal. Existing gcloud active credentials require reauthentication; existing trusted SSH worked without new accounts/keys or provisioning, so credential recreation was unnecessary. No host service, schedule, file, permission, data, backup or release tag was changed.

**Concrete existing release-path gap:** tooling `9c0acad4c28c7fe1870c6396e2cf9d3892c3105e` has no exact profile for `7073290`. Its ratings contract permits four runtime paths, whereas this restoration also changes `bookings/templates/bookings/modern_site.html` (five paths). The documented actual-host writer-exclusion/private-readiness binding remains unqualified; source-only/fixture success is not a live fence. The general deploy command provisions accounts and runs setup and was NOT used as a bypass. No post-deployment viewport PASS is claimed. Owner release approval is retained, not replaced by a new Viber approval gate. Minimum remaining release work is bounded exact-payload adapter/maintenance compatibility, not application redesign or another generalized framework.

[Protected comparison/preflight record](https://drive.google.com/file/d/1zegx7O5f4JrtRkZQxU4vnp4IfI6HWzzd/view). Existing feature IDs: `ops.admin.workspace`, `ops.dashboard.load`, `public.stays.guest_ratings`, `public.home.stay_comparison`, `ops.release.code_only`. No admin correction or production activation is counted as complete. Comparison runtime and tabs are intentionally retained for Piter; unused release staging is removed. Stripe remains HOLD.


**Current owner-authorized actual-local restoration - December 15, 2026:** Piter approved the original-look recovery after viewing the old application. Canonical local now runs development source `707329021c7264865d0b3534a5ce27cd3325c2b6` (shared-card application `18fd9e7`) at http://127.0.0.1:8000/ and https://local.mladis.com/. Both rotating rating widgets, original hero-card/metrics structure, three equal property cards with gold rating badges, trust/map and nearby-area layout are restored. **One PublicStay model, one reusable StayCard (hero/listing/map), one StayGuestRating renderer; Home and About use the same listing component.** Names and deposit policy come from existing model/settings data. [Actual canonical-local visual QA](https://github.com/pzg8794/MLADIS/blob/611f0925d8fc69172530cd73cedf70b83a5a1bb3/docs/qa/evidence/guest-ratings-restoration/canonical-local-2026-12-15/README.md).

**Verification:** 343 Django bookings tests, 2 domain tests, 30 ratings browser cases and 3 actual-local home/About viewport cases passed. Actual five-second listing-specific rotation, wraparound and pause/previous/next passed; no page JS errors, broken images or overflow in the tested public flows. Django check and migration drift passed; Django build and actual served JS/CSS hashes matched. Source-only peer review found no concrete bugs; runtime results remain worker-executed. Existing 4.93/42, 4.88/24 and 4.69/26 snapshots were used, not fabricated or freshly scraped ratings. No unapproved testimonials or guest identities. Maps tiles/overlays render; anonymous headless place-info panel remains intermittently unavailable and is not claimed verified.

**Scope and preservation:** This is RESTORATION / DEFECT CORRECTION, not new full-site progress. Actual-local public browser verification is PASS; production candidate is NOT DEPLOYED / NOT TESTED. Existing formal release marker remains `release/2026.12.12-3`, not the active development source. No new release tag or release-tooling qualification is claimed. Owner edits/staged changes and 0600 file modes preserved; verified private rollback backup retained. No auth changes, agent/provider POST, customer communication, real payment or Stripe action. Old comparison ports 8001/8002 are closed; actual local remains running. Piter remains visual approval authority; Viber informed, not an additional GO gate.

**Protected evidence:** [same-feature archive](https://drive.google.com/file/d/101Uq5NYuU5QXj-KyQI9vFU5KHMRevjFv/view), 2,829,552 bytes, SHA-256 `9ec5129016c520358ed5083f909a2c2ffe73ecc3c6cb4270cf4194367fa0d4e2`; Google metadata checksum, existing parent and five named-user grants verified, no broad link access. Earlier checkpoints below are historical and do not describe the current local source.


**Owner-requested parallel comparison - December 15:** older `3f15dc4` runs at http://127.0.0.1:8001/ beside unchanged canonical local http://127.0.0.1:8000/; accepted restoration `d851cfb` is visible at http://127.0.0.1:8002/. Actual same-public-data browser comparison confirms both original rating widgets exist in the old source, are absent on current canonical local, and are restored in the isolated preview. All three versions rendered at 1440/834/390 without page JS errors, broken images or horizontal overflow. Restored five-second rotation, listing-specific scores/counts, wraparound and pause/previous/next passed; served JS/CSS match committed candidate bytes. [Revision-pinned visual QA](https://github.com/pzg8794/MLADIS/blob/537fab0a176e520e7dc4d9f3695ffb448f5df4a1/docs/qa/feature-verification-ledger.md#actual-parallel-ratings-comparison---december-15-2026). Public-only data, no copied customers/credentials, write requests rejected, providers disabled. **PITER VISUAL REVIEW; canonical activation NOT DONE.** Viber informed only. Intentional review runtimes retained; unused task debris removed. [Protected evidence](https://drive.google.com/file/d/15-z78rMuM5XeI4lbn-MY013tsVg-nJKz/view), 1,545,663 bytes, SHA-256 `08ddc14ea19d5743d45130a776951b39834581c4dd7365c608d702743a2cfe78`, exact provider checksum and five named-user grants verified. Earlier Viber-approval gate text below is historical, not the owner's current authority.

**Ratings release dependency - 2026-12-15:** tooling candidate `9c0acad4c28c7fe1870c6396e2cf9d3892c3105e` is pushed for independent review. It integrates the bounded native private adapter and corrects backup fidelity without changing the original raw source/media seal. Nine backup-specific cases, native/transaction contracts and actual private Django plus exact profile rehearsals total **33 executed PASS, zero final skips**. [Exact QA](https://github.com/pzg8794/MLADIS/blob/9c0acad4c28c7fe1870c6396e2cf9d3892c3105e/docs/qa/ops.release.code_only.md); [Viber handoff](https://github.com/pzg8794/Viber/issues/3#issuecomment-7727689413). Earlier failed dependency/archive/raw-byte runs are retained. Existing app `d851cfb` and packaging `6ea725e` remain frozen. **Actual activation NOT DONE.** Earliest reserved gate is Viber acceptance of this exact tooling plus the minimum executable trusted actual-native authority/maintenance binding; none was installed or qualified on serving hosts. No more generalized infrastructure prototypes. Code-only evidence `ops.release.code_only-9c0acad-native-backup-fidelity-qa.tar.gz`: 9,203 bytes, SHA-256 `da2ea155fd4f55c95e59ff6f538affc7d23d826fa7a49074f456dc917e26b6da`, protected named-user access verified. Both sites remain `2026.12.12-3`; Stripe HOLD.

**Current restoration checkpoint — 2026-12-15 (supersedes older gate text below).**
Both actual environments still identify `release/2026.12.12-3` / `cb1b89e`.
The original two rotating rating slots and genuine scores remain absent;
restoration app `d851cfb` and cumulative packaging `6ea725e` are independently
ACCEPTED but NOT ACTIVATED. No new ratings implementation is needed.
The existing ledger now indexes 78 recorded IDs (63 previous rows plus 15
previously documented omissions); that is coverage, not 78 verified features.
See the [itemized restoration audit](https://github.com/pzg8794/MLADIS/blob/review/website-operational-assessment/docs/qa/feature-verification-ledger.md#december-15-restoration-audit)
for removed functionality, already repaired behavior, intentional integrity
removals and each workstream's first incomplete gate.

Actual read-only browser audit: **24/24** home/stay/viewport cases rendered
with rules, inquiry form and agent section, no broken images/overflow or
application JS errors. Both rating widgets are absent. Complete baseline
fixture regression: **363/363 passed**, after fixing missing fixture source
and static inputs, not application code. No live transactions or providers.
Regular-manager/client ownership and all current transactional workflows
remain unverified; historical or synthetic passes do not close them.

**One increment at a time:** ratings actual-local restoration first. Reuse
Viber's accepted native private adapter/split-path direction (`dadbd40`);
no repeated application work or generalized framework. Current release
HOLD remains until the exact maintenance and release decision is cleared.
The existing normal-writer readiness path cannot run while fenced; Linux
split/lease/transaction contracts are on a separate lineage and must not be
mistaken for integrated native tooling. [Current Viber request](https://github.com/pzg8794/Viber/issues/3#issuecomment-7726369744).
Access correction `928d11a` remains a separate baseline-derived preparation,
not authorization to deploy divergent `codex/dev`. Stripe stays HOLD.

Website scope reviewed: 2026-12-12 (America/New_York). **Overall: not fully
operational end to end.** The public site is serving. The verified live/local
baseline is [Release 2026.12.12-3](https://github.com/pzg8794/MLADIS/tree/release/2026.12.12-3)
(`cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`).

**Start here for completion.** Viber and workers use this table to select and
close bounded work, the [feature verification ledger](https://github.com/pzg8794/MLADIS/blob/review/website-operational-assessment/docs/qa/feature-verification-ledger.csv)
for feature IDs and per-environment results, and the
[functional verification plan](../qa/full-site-functional-verification-plan.md)
for the role and workflow checklist. The [operational assessment](https://github.com/pzg8794/MLADIS/blob/review/website-operational-assessment/docs/qa/website-operational-assessment-2026-12-11.md)
and individual release records explain the evidence. Use the protected Drive
copy of this master for evidence-folder links; keep private evidence out of Git.

| Workstream | Done | In Progress / Blocked | Next completion tasks |
| --- | --- | --- | --- |
| Public website | **Actual canonical-local restoration PASS**, source `7073290`: original hero/card/map layout and both rotating rating slots restored; shared stay cards/badges on Home and About; authentic per-listing aggregates. 343 backend + 2 domain + 30 ratings + 3 viewport cases passed. [Visual QA](https://github.com/pzg8794/MLADIS/blob/611f0925d8fc69172530cd73cedf70b83a5a1bb3/docs/qa/evidence/guest-ratings-restoration/canonical-local-2026-12-15/README.md). | Production candidate NOT DEPLOYED / NOT TESTED; formal marker remains prior baseline. Third-party map place-info intermittent in anonymous headless browser. No transactional or provider acceptance implied. | Piter reviews actual local. Production only under separately approved bounded release; no new feature or generalized release framework. Existing private backup and owner work preserved. |
| Availability, pricing, and inquiries | Live date/guest-fit checks passed. Sandbox confirmed collision handling and payment-free inquiry creation with validation, retry, deduplication, and reservation reference. | Current site requests a quote rather than giving an automatic all-in total. Real current production inquiry and notification delivery not verified. | Run one approved safe inquiry canary. Reconcile guest receipt, staff record, inventory and notification without taking payment. Verify disclosed fees, deposit and terms against a reviewed quote. |
| Sign-in and account recovery | Sign-out, invalid-credential feedback and responsive sign-in shipped. Support-help `account.authentication.recovery` deployed and passed on production and canonical local at 1440/834/390, including synthetic retry and CSRF logout. | Support help is closed. Automated password reset and email delivery are not verified by this release. | Keep automated recovery and mail verification separate from the shipped support link. |
| Guest reservation management | Reference, progress, edit, cancel, history, stay identity, contact host, amount preview and load-recovery increments shipped. Synthetic edits and cancellation verified. | Full current production guest journey is not verified; replay and cross-account boundaries still need current evidence. | Verify a protected guest journey across detail, edit, retry, history and cancellation; confirm persisted state and access boundaries. |
| Staff quote, receipt and cancellation | Sandbox staff-issued quote, guest acceptance, simulated checkout and receipt checks passed on held candidates. Pending/confirmed receipt, hold/cancellation status and tablet overflow fixes verified in isolation. | Financial workflow corrections held; no current production end-to-end sign-off. | Approve exact application/migration release and rollback; verify staff issuance and guest acceptance of stable terms before payment. Reconcile receipt, reservation, inventory and cancellation state. |
| Payment providers and deposit | Sandbox signed fixture callbacks, retry/deduplication and hold release passed; PayPal terminal-state safeguard and Stripe fail-closed signature checks passed locally. | Stripe on HOLD; upstream signed delivery and real provider sandbox checkout/reconciliation remain open. | Use separately approved Stripe/PayPal test accounts; prove authorization, deposit, callbacks, retry, cancellation and ledger reconciliation without real charges. |
| Booking agent | **`public.agent.payment_guidance` setup/fallback shipped and closed.** Previous read-only local/live smoke passed at 1440/834/390. Viber accepted provider-prompt candidate `3853304` and its 22 isolated tests. | **HOLD:** `2026.12.12-4` rolled back locally after raw SQLite hash drift. Production was never activated; both serve `2026.12.12-3`. Seeded FAQ and broader P1 remain open. | Provider-prompt release remains held under [current Viber gate 7667403347](https://github.com/pzg8794/Viber/issues/3#issuecomment-7667403347). See Release and parity for the bounded tooling prerequisite; no retry, FAQ change, tag movement or live runtime touch. |
| Owner, staff, and admin | Sandbox reservation search, selection, staff access and status update worked. Ops route rendering observed. | Broad role/action coverage, reconciliation and reporting incomplete. | Verify owner/staff/admin permissions and actions in calendar, properties, guests, workboard, payments/deposits, maintenance, reports and admin/settings. Verify changes in both UI and durable state. |
| Release and parity | Last recorded serving baseline: `2026.12.12-3`. [Admission-only qualification](https://github.com/pzg8794/MLADIS/blob/4faaec12c992d9a8fef428c9319d8b0b3683caf5/docs/qa/ops.release.code_only.md#admission-only-qualification) passed in the isolated Linux guest after authenticated maintenance recovery. | **`ops.release.code_only`: RELEASE HOLD.** No live admission, host qualification or Stripe work; Viber accepted the isolated admission design and source only; native verification remains pending. | Consolidate actual host and native macOS prerequisites into one owner maintenance decision: privileged/external writer exclusion, protected installation, ingress, callback downtime/reconciliation and canonical-local-first sequence. No release retry. |

**Guest ratings current checkpoint:** Actual canonical local is restored and browser-verified on `7073290`; production remains unchanged and the candidate is not deployed. [Exact current evidence](https://github.com/pzg8794/MLADIS/blob/611f0925d8fc69172530cd73cedf70b83a5a1bb3/docs/qa/evidence/guest-ratings-restoration/canonical-local-2026-12-15/README.md). Earlier tooling and fixture acceptances below remain historical and are not actual deployment proof.

**Guest ratings rotation (public.stays.guest_ratings): RESTORATION / DEFECT CORRECTION.** Candidate d851cfb restores both original slots; [full-page visual QA and timed proof](https://github.com/pzg8794/MLADIS/blob/0421a1b267a8c6e60494a44c4d4e62533a839da3/docs/qa/feature-verification-ledger.md#rotation-restoration-candidate). 33/33 browser scenarios and 38/38 focused Django tests in fixtures. Existing accepted 860585d and 12e7e97 are unchanged. Earliest gate: Viber independent acceptance of the exact restoration candidate. Canonical local/production NOT_TESTED; host preflight, release and Stripe HOLD.

**Guest ratings cumulative release:** Viber accepted exact restoration app d851cfb. New exact cumulative profile 6ea725e from 12e7e97: 4/4 isolated targeted checks; independent review pending. Both authorized metadata readbacks reported release/2026.12.12-3 and 210/210 tracked runtime paths matching. HOLD for native writer exclusion and private write-denied readiness/rollback binding; shared writer/operator storage is directly writable. Local and production feature activation NOT_TESTED. No backup, tag, release or Stripe GO. [Maintenance decision](https://github.com/pzg8794/MLADIS/blob/6ea725ecca298908a4b287265de2a640872ca7d9/docs/qa/ops.release.code_only.md#cumulative-guest-ratings-restoration-preparation).

**Guest ratings latest maintenance gate (2026-12-13):** Viber accepted frozen app `d851cfb` and packaging `6ea725e` ([disposition](https://github.com/pzg8794/Viber/issues/3#issuecomment-7684153522)). [Native macOS qualification `7b4c634`](https://github.com/pzg8794/MLADIS/blob/7b4c6344a4076b8c009d2a0b98c40774490c8341/docs/qa/ops.release.code_only.md#native-macos-ratings-maintenance-qualification): 7/7 passed in disposable resources, including private Django, kill/recovery, exact rollback and controlled fixture reopening. The same owner can still write detached backing storage; the passing fixture does not clear the actual-host gate. Next: Viber review the exact trusted storage/service binding and obtain separate owner authority for those changes and an outage. Actual local/VM verification NOT_TESTED; activation, production and Stripe HOLD. Protected evidence remains under `ops.release.code_only`.

**Record every cycle before starting another.** Select one row and its existing
feature ID. Record the scope, exact candidate, dependencies, local evidence,
Viber review decision, release/rollback identity and post-release checks in its
feature ledger and release record. Update the corresponding summary above and
the protected Drive master view. A sandbox PASS does not mark a production step
done. Do not treat a healthy page, a screenshot, or a payment test double as
end-to-end acceptance. Preserve prior evidence and keep HOLD, BLOCKED and
NOT TESTED distinct.

Protected maintenance QA: 51905 bytes, SHA-256 `93a14e0a04291f604052e44e3ef71dcd9e3d156ca9695021c34538c334e6501d`; existing feature folder and five named users verified. Both distinct two-boot scenarios passed on the candidate (4/4 phases); separate existing Linux split regression 1/1 and ordinary macOS 25/25. Earlier failed fixture/host attempts retained and not counted as passes.

**Writer admission after maintenance: isolated PASS; independent review pending; RELEASE HOLD.** Feature `ops.release.code_only`, [exact candidate `4faaec1`](https://github.com/pzg8794/MLADIS/commit/4faaec12c992d9a8fef428c9319d8b0b3683caf5), direct child of `07e936d`, three permitted files only. Two three-boot guest runs: 6/6 phases. Single-use owner permit and verified read-only recovery gated restored writer modes; stale/replayed permits, missing/tampered evidence and obsolete OPEN rejected. Four actual admission interruption points covered. Real synthetic web and timer committed; separate failed timer startup drained without losing newer web data. Reboot rejected an unrevoked prior-boot epoch; SQLite and media insert/edit/delete retained. Split regression 1/1; ordinary macOS 25/25. Protected archive in existing feature folder, 33869 bytes, SHA-256 `e40209d95d0d555a3d3ed390cd1b36d0c28624d8387ecae794b1697226d1ea2b`, byte and same five named-user access verified. No serving-host access, installation, tag, provider or deployment. Stripe HOLD.

**Post-reboot maintenance recovery: isolated PASS; independently accepted; RELEASE HOLD.** Feature `ops.release.code_only`. [Exact candidate](https://github.com/pzg8794/MLADIS/commit/07e936db19ad43878d4205211d8600bbf9dd4cf0), direct child of `84eb47c` under [Viber LOCAL GO 7668745505](https://github.com/pzg8794/Viber/issues/3#issuecomment-7668745505), three permitted files only. Recovery authenticated the original evidence, current permission and a new backup; it restored only starting source and identity after reboots at the original source and identity cut points. SIGKILL during maintenance at source, identity and disposition resumed in a fresh process. Private Django passed, the original journal survived as protected history, SQLite/media remained unchanged, and writer admission remained closed. Interrupted original rollback and another reboot during maintenance were not exercised. Report and protected evidence are in the existing Drive master. No serving, tag, provider or Stripe activity.

**Persistent writer admission: isolated two-boot PASS; independently accepted; RELEASE HOLD.** [Exact test/QA candidate](https://github.com/pzg8794/MLADIS/commit/84eb47c469a186a7e27a2a315a9a4f3dd45dd815), direct child of `c8521d4` under [Viber LOCAL GO 7668010464](https://github.com/pzg8794/Viber/issues/3#issuecomment-7668010464). Controller SIGKILL left the authenticated pending journal. Two actual boots on one disposable disk demonstrated that automatic, scheduled and manual starts and restarts cannot reuse old admission, even with an old positive legacy grant. Private Django was write-denied and healthy. Original journal, authenticated evidence, SQLite and media survived unchanged. The unchanged supervisor denied recovery, lease recreation and reopen. First boot 1/1, reboot 1/1, separate split binding regression 1/1, macOS ordinary 25/25. Protected evidence 26760 bytes, SHA-256 `b7fec5fe696959a5d63bdef5ea97a489410e2cdbf11425a3b54f20cda8953957`; existing Drive evidence and five named users verified. No application change, live access, deployment, tags or Stripe.

**Protected split-path binding: isolated PASS; independently accepted in [Viber 7668010464](https://github.com/pzg8794/Viber/issues/3#issuecomment-7668010464); RELEASE HOLD.** Feature `ops.release.code_only`; [exact four-file candidate](https://github.com/pzg8794/MLADIS/commit/c8521d4f2c60c5b5b086b19252ab9938555a4d32), direct child of `b1bdb9d`. Original authenticated supervisor evidence and lease bind the fixed paths and sealed SQLite/media to the existing journal. Private Django, exact app-pair forward, rollback, health-failure restoration and fresh-exec recovery after actual SIGKILL passed. No writer restart or configuration changes outside fixtures. Split Linux 1/1; 13 distinct legacy checks passed across isolated runs, plus a separate inverse reboot. The shared-snapshot inverse error was reproduced at the unchanged base and passed on a fresh candidate disk. Serial macOS: 79 passed, 14 guest-only skips; exact candidate ordinary retest: 25/25. Protected archive 37448 bytes, SHA-256 `0a89bc279d71e933db93d0c2fffa6732b7d5bed49b041ca81204c887717c15f3`, same five named users in existing feature folder. Next prerequisite: qualify a persistent boot/admission binding that denies normal writers after power loss before any proposed installation. Production/macOS writer coverage, owner approval, release and Stripe remain held.

**Offline split-layout installation/rollback: bounded guest evidence independently accepted; existing adapter BLOCKED; RELEASE HOLD.** [Candidate `b1bdb9d`](https://github.com/pzg8794/MLADIS/commit/b1bdb9d9dd44321b1e35b1a8e4ddbe987388d768) direct child of `01670b7`; only the release test and feature QA. Exact existing application `cb1b89e` verified unchanged. Original and current synthetic datasets passed pre-write and post-write reversals, preserving DB/media insertion, update and deletion without stale restore or a second writable dataset. New boot on the same disk retained closed admission and original evidence; no lease recreated. Unchanged supervisor/runtime/transaction/release entrypoints; split paths and baseline-only release remain rejected. No serving access, release, provider or Stripe action.

**VM installation/rollback plan: documentation complete; independently accepted for offline rehearsal; RELEASE HOLD.** Under [Viber LOCAL PLANNING GO 7666747602](https://github.com/pzg8794/Viber/issues/3#issuecomment-7666747602), [exact plan `01670b7`](https://github.com/pzg8794/MLADIS/commit/01670b77cbc91633011d0478b1fffdadfd4e6fb9) changes only `docs/qa/ops.release.code_only.md` from `820a0a7`. Seven-stage verification/abort/inverse matrix, proposed protected layout and adapter compatibility gaps, canonical-local-first gate and owner checklist. Protected planning receipt: 1,705 bytes, SHA-256 `d0fa9d1bdc848fd3e6c5f0777f8f234c98525813ab204abd3cdb3446da727714`, named-user-only access verified in the existing tooling folder. No new live facts or runtime tests; no host access, deployment, tag changes or Stripe activity.

**Standalone Linux supervisor: guest verification PASS; independently accepted in isolation; RELEASE HOLD.** Feature `ops.release.code_only`, [exact three-file candidate](https://github.com/pzg8794/MLADIS/commit/820a0a72e73e85b08d1af66e3efb07fd7f9f60d2), direct child of `d83cbea`; pinned adapter/transaction and ordinary dispatch unchanged. Standalone exact test 1/1, combined guest 12/12, serial macOS 79 passed and 12 intentional guest-only skips. New interpreter recovered the durable journal after actual SIGKILL without sampling a new drain. Guarded reopen only after explicit proof. Protected archive: 32,349 bytes and SHA-256 `79c003a4b9f823ada6cdc946661388aea89bf8f46148247059ce010ec564be48`, verified in the existing feature folder with the same five named grants. No serving access, live wiring, deployment or Stripe work.

**Fenced-Systemd adapter: ISOLATED VERIFIED; independently accepted; RELEASE HOLD.** Feature `ops.release.code_only`; [exact candidate `d83cbea803c279c8a061252d4a27e120043447bf`](https://github.com/pzg8794/MLADIS/commit/d83cbea803c279c8a061252d4a27e120043447bf), direct child of `f6424f3`, four approved files only. The protected QA archive is 46,114 bytes, SHA-256 `0da40f70ae531204056fda4c5783b051ff6d19937ac5844796f7c5d694a74984`; existing Drive feature folder and named-only access verified. Linux 11/11 PASS; serial macOS 79 PASS, 11 guest-only skips. Actual SIGKILL after source and identity writes; fresh recovery under the original authenticated lease. Private readiness only; lost proof retains the journal. No production supervisor or wiring; no serving access or deployment; Stripe HOLD.

**Viber authorization for this candidate: RELEASE HOLD; LOCAL TOOLING GO — minimal protected split-path binding only.** [Viber 7667403347](https://github.com/pzg8794/Viber/issues/3#issuecomment-7667403347) independently reviewed exact `b1bdb9d9dd44321b1e35b1a8e4ddbe987388d768` (direct child of `01670b7`, two permitted paths). Protected archive independently downloaded/hash-verified: 32,369 bytes, SHA-256 `90d29d2b1342cb49e040d6264132a6961e99633463c4477ef2a335af0b8c898b`, original tooling folder and five named grants. Final logs: install/inverse 1/1, second boot 1/1, macOS 79 pass/13 expected skips, no failures; tests not independently rerun. Same authoritative current fixture DB and media file hashes preserved after insert/edit/delete. Existing supervisor/adapter/receipt refused split binding and baseline-only release correctly; actual boot enablement, compound move interruption and full production service rollback not qualified. Next exact `b1bdb9d`: explicit root-trusted split path binding for fenced runtime/supervisor, canonical data/config/interpreter/backup and private readiness; preserve original journal/lease, profile and receipt checks, test baseline and prior exact agent-prompt pair only in guest. Only existing runtime, supervisor (path/context only), release test and QA document may change. No transaction/dispatch/app/deploy changes or live wiring. Actual privilege/external/ingress, callback/maintenance, macOS and separate owner approval remain blockers. App `3853304`, actual runner `0052f73`, serving `2026.12.12-3`, immutable attempt `2026.12.12-4` unchanged; Stripe HOLD.

**Historical Viber gate: RELEASE HOLD; LOCAL GO — one offline installation/rollback rehearsal only.** [Viber 7666859491](https://github.com/pzg8794/Viber/issues/3#issuecomment-7666859491) reviewed exact `01670b77cbc91633011d0478b1fffdadfd4e6fb9` (direct child of `820a0a7`, one existing QA document, +217 lines). Protected planning receipt independently downloaded/hash-verified: 1,705 bytes, SHA-256 `d0fa9d1bdc848fd3e6c5f0777f8f234c98525813ab204abd3cdb3446da727714`, original tooling folder and five named grants. No new host observations or runtime tests. The split layout needs explicit SQLite/media/config/backup binding compatibility; pinned app MEDIA_ROOT is app-relative, current verifier expects app-relative paths. Next: disposable persistent-disk systemd guest only, from `01670b7`, unchanged app baseline `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`. Only existing release test and QA doc may change; temporary guest bindings allowed. Prove install/inverse, exact invocation drain, readiness, crash/reboot/commit-gap closure and post-reopen rollback preserving CURRENT DB/media with synthetic newer writes/deletions. Preserve and report unchanged adapter/supervisor/receipt refusal; no bypass, no app release or core changes. Actual host privilege/external coverage, ingress/callbacks, macOS and separate owner approval remain blockers. App `3853304`, actual runner `0052f73`, serving `2026.12.12-3` and immutable attempt `2026.12.12-4` unchanged; Stripe HOLD.

**Historical Viber gate: RELEASE HOLD; LOCAL PLANNING GO — VM installation/rollback design only.** [Viber 7666747602](https://github.com/pzg8794/Viber/issues/3#issuecomment-7666747602) independently reviewed exact `820a0a72e73e85b08d1af66e3efb07fd7f9f60d2` (direct child of `d83cbea`, three approved paths; adapter/transaction unchanged). Protected archive independently downloaded/hash-verified: 32,349 bytes, SHA-256 `79c003a4b9f823ada6cdc946661388aea89bf8f46148247059ce010ec564be48`, original tooling folder and five named grants. Final logs Linux 12/12, serial macOS 79 pass/12 expected skips, zero failures; separate standalone 1/1 overlaps Linux count. Tests not independently rerun. Standalone exec retained original authenticated drain and recovered after actual SIGKILL, but guest-only single-boot RAM state and privileged harness, original invocation completion attribution, writable APP ancestry, real privilege/ingress, reboot/reopen gaps and callback handling are not installation-qualified. Next from exact `820a0a7`: update existing QA doc with one owner-reviewable VM trust/storage/identity layout, installation and exact rollback matrix, maintenance and callback reconciliation, unknowns and separate approval gates. No new implementation or host access. Native macOS remains a distinct gate; canonical local first for application release. App `3853304`, actual runner `0052f73`, serving `2026.12.12-3`, immutable attempt `2026.12.12-4` unchanged. No installation, deployment, tag, provider, learning, FAQ or Stripe.

**Historical Viber gate: RELEASE HOLD; LOCAL TOOLING GO — standalone Linux supervisor qualification only.** [Viber 7666125251](https://github.com/pzg8794/Viber/issues/3#issuecomment-7666125251) reviewed exact `d83cbea803c279c8a061252d4a27e120043447bf` (direct child of `f6424f3`, four approved files). Protected archive independently downloaded and hash-verified: 46,114 bytes, SHA-256 `0da40f70ae531204056fda4c5783b051ff6d19937ac5844796f7c5d694a74984`, original tooling folder and five named-user grants. Final logs 11/11 Linux, 79/90 macOS passes and 11 guest-only skips, zero failures; actual controller SIGKILL and forked fresh adapter recovery; tests not independently rerun. Supervisor is still fixture-bound with inherited observations; root-owned runtime ancestry and protected code are incompatible with current shared operator storage absent separate installation approval. Next from exact `d83cbea`: only new `code_only_writer_supervisor.py`, existing release test and QA document, qualify a standalone guest supervisor that validates original durable proof after independent exec, fixed trusted code/storage/unit/identity boundaries, separate private readiness and guarded reopen; unchanged adapter/transaction and ordinary dispatch. Representative operator/external bypass cases in guest only; unresolved real privilege/ingress, native macOS and maintenance/callback coverage remain HOLD. No host access, installation, deployment, release tag, provider, real payment, learning, FAQ or Stripe. App `3853304`, runner `0052f73`, serving `2026.12.12-3`, immutable attempt `2026.12.12-4` unchanged.

**Historical Viber gate: RELEASE HOLD; LOCAL TOOLING GO — isolated fenced-Systemd adapter only.** [Viber 7665623398](https://github.com/pzg8794/Viber/issues/3#issuecomment-7665623398) independently reviewed exact `f6424f3f839751d3d1b0237536d39f5c235773a9` from `cf12b211` (two permitted files only). Protected archive independently downloaded and verified: 31,219 bytes, SHA-256 `51b35e720f1509dcb59b43efe9f922ceac2e7db8e730f283171e65d8690e5219`, existing tooling folder and five named users. Final logs: Linux 11/11 PASS; serial macOS 79 pass/11 intentional guest-only skips, zero failures. Graceful synthetic service drain, closed admission after coordinator death and private write-denied Django forward/rollback/recovery pass in guest. Existing Systemd adapter rejects a stopped normal writer; current transaction lacks continuous authenticated lease binding. Next exact scoped adapter candidate on `f6424f3`, limited to runtime/transaction, existing release tests and QA doc, retain all existing checks and add fenced-only journal and continuous lease verification. Keep vm_request/local_request, controller and live service entrypoints unchanged; no activation of normal writer or automatic reopening. Native macOS, actual ingress, privileged/external coverage, maintenance/callback reconciliation and owner authorization remain unresolved. App `3853304`, actual runner `0052f73`, serving `2026.12.12-3`, historical attempt tag `2026.12.12-4` unchanged. No serving access, release retry, real payment/provider, learning, FAQ or Stripe.

**Historical Viber gate: RELEASE HOLD; LOCAL GO — disposable systemd service binding only.** [Viber 7665245951](https://github.com/pzg8794/Viber/issues/3#issuecomment-7665245951) independently reviewed exact `cf12b2111ca16aab496ddf16ff0c96e1f306cf27` from `fc2d3398`; source changes limited to release test and QA document. Reported Linux 10/10 pass and serial macOS 79 pass, 10 Linux-only skips, zero failures. Both prior synthetic HTTP errors passed sequential reruns; cause not independently established. Private Django readiness passed for pinned baseline and target with synthetic seeded DB and write-denied UID. Protected evidence metadata: 20,106 bytes, SHA-256 `2d72df35cecb4db50acb0e50e6d83726acd12877d0d5947c0295f24f00af3ada`, original tooling folder and five named grants. Source and metadata reviewed, worker test runs not independently repeated. Next: actual systemd PID 1/cgroup guest rehearsal from `cf12b211`, one real Gunicorn service binding and payment oneshot/timer synthetic transaction job; prove graceful completion, descriptor drain, ingress/admission closure, crash recovery and guarded reopening with unchanged backup/identity/journal checks. Only existing focused release test and QA doc may change; no real payment command, serving host access, application or runner edits, deployment or tag changes. Native macOS, privileged/external coverage, owner-approved maintenance, callback reconciliation remain open. App `3853304`, runner `0052f73`, serving `2026.12.12-3` and immutable attempt tag `2026.12.12-4` unchanged; Stripe HOLD.

**Historical Viber gate: RELEASE HOLD; LOCAL GO — isolated Linux supervisor/readiness only.** [Decision 7664831417](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664831417). Exact OS separation candidate `fc2d33980017f00c13c00628fb5b96a035e2fb87` independently reviewed; protected archive 11,332 bytes / SHA-256 `9c7289c21a4b5eee5f7650a6785890d154ec655b8247f42d1fbcf5b0df94e72b` independently downloaded and verified, existing tooling folder and five named users. Linux 6/6 PASS, macOS 44 focused passes and 28 selected non-HTTP passes; combined 77 passed, six skipped, two synthetic baseline HTTP 404 errors, not a clean pass. DAC blocks tested unprivileged writers but does not revoke pre-existing writable FDs; root and unmanaged writers remain a gap. One disposable Linux kernel supervisor rehearsal from exact `fc2d339`, testing complete descendant/FD drain, crash-closed recovery/reopen and real Django/Gunicorn write-denied health/home/assets. Rerun failed HTTP cases sequentially without shared listener. Only existing release test and QA doc may change; if kernel containment or readiness fails, report specific HOLD. Native macOS, privileged/external coverage and maintenance/callback reconciliation remain open. App `3853304`, runner `0052f73`, serving `2026.12.12-3` and historical attempt tag `2026.12.12-4` unchanged. No live host, deployment, FAQ, provider, learning or Stripe activity.

**Next increment: LOCAL GO — provider-facing inquiry guidance only.** Existing feature `public.agent.payment_guidance`, exact base `release/2026.12.12-3` / `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`; see [Viber decision 7661979214](https://github.com/pzg8794/Viber/issues/3#issuecomment-7661979214). Edit only literal payment/inquiry text in `BookingAgentService._instructions`, `_booking_workflow_context` and `_response_template_context` (`airbnb_agent/bookings/services.py`), plus focused `AgentAPITests` (`bookings/tests.py`). The deployed provider instructions incorrectly require a $200 damage-deposit authorization/checkout immediately after the inquiry; change them to say inquiry submission is payment-free and later payment/deposit requires separately reviewed terms. Preserve FAQ, knowledge sources, routing, provider and learning behavior, assets and every other feature. Use isolated fake-provider Django tests for both prompt inputs and regression, Django/migration checks, disposable data and denied networking. Return exact candidate/evidence; **do not contact either running environment, deploy, tag, use live agent POSTs, or call providers. Stripe HOLD.** Setup/fallback scoped release below remains closed; this does not close the broader P1.

**Provider-prompt RELEASE GO (Viber 7663557831):** Exact unchanged application `38533041309454dc71e744d3682032f4727e8140` and mode-preserving tooling `0052f73dadf872855fac8794df1850747a89a8e0` passed independent source review. Protected rehearsal archive: 5,288 bytes SHA256 `c06a98ce76a8c397cc161196bfb0ddbf29ec5bab21573ccc360402ce3c6ea25d`, 66 final tests passed. Prepare unoccupied successor `release/2026.12.12-4`, manifest-only child of accepted app; exact rollback `release/2026.12.12-3` / `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`. Require both exact preflights and fresh protected backups before either activation; canonical local first, then strict VM. Read-only 1440/834/390 smoke only; NO live agent POST, real provider, mail, learning or Stripe. If gates fail recover/rollback. Release GO is not deployment or live behavior proof. Seeded FAQ and broader P1 remain open. [Exact decision](https://github.com/pzg8794/Viber/issues/3#issuecomment-7663557831).

**Provider-prompt local verification: PASS; independently accepted.** [Exact candidate `3853304`](https://github.com/pzg8794/MLADIS/commit/38533041309454dc71e744d3682032f4727e8140) changes only text in the three approved methods and focused tests. Baseline failed three method checks and four fake-provider HTTP cases; candidate passed 22/22 AgentAPITests, Django checks and migration drift. The seeded deposit FAQ answered before the provider in the first isolated test; it and production FAQ state were outside scope. No financial records or outbound mail in the provider fixture. Both serving environments remain on `2026.12.12-3`; no deploy, live POST, real provider or Stripe activity. Protected QA: `public.agent.payment_guidance-3853304-provider-prompt-local-qa.zip` (3271 bytes; SHA-256 `9d6bccb4f1317d8be3712cd1416e305e19677009e73af97c1dc4dd2b06bea667`). The existing QA parent and five named-user grants were verified.

**Exact provider-prompt tooling: LOCAL REHEARSAL PASS; RELEASE HOLD.** Under [Viber LOCAL TOOLING GO 7662072042](https://github.com/pzg8794/Viber/issues/3#issuecomment-7662072042), [tooling `0052f73`](https://github.com/pzg8794/MLADIS/commit/0052f73dadf872855fac8794df1850747a89a8e0) adds `agent-prompt-3853304` for the unchanged app and exact rollback `release/2026.12.12-3`. The profile pins both 210-path bytes/mode maps and permits only `bookings/services.py` and `bookings/tests.py`. All 66 tests passed (13 new and 53 existing), including forward, rollback and interrupted recovery in disposable local and strict VM-style fixtures. No deployment tag or live access. Protected QA: `ops.release.code_only-3853304-0052f73-local-qa-2026-12-12.zip` (5288 bytes; SHA-256 `c06a98ce76a8c397cc161196bfb0ddbf29ec5bab21573ccc360402ce3c6ea25d`), verified in the existing tooling folder with the same five named users.

**Read-only host writer inventory: reviewed; RELEASE HOLD maintained.** [Handoff 7664397806](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664397806) reports both hosts on `release/2026.12.12-3` by metadata only; operator/web share DB/directory write/replace capabilities on canonical local and operator/web/payment share them on VM; other privileged/external paths UNKNOWN. Protected 12,292-byte evidence SHA-256 `d66a1bc1ff849325b6390e5613b0556a01588c494a44090df984bc551417bc28` and original five named grants verified. **Next LOCAL GO:** [Viber 7664503679](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664503679), existing `ops.release.code_only`, offline separate-account storage fence and read-only readiness feasibility only, exact design base `dec05f42d19c6a38048180983d83976bab6edf7b`; actual runner `0052f73` and accepted app `3853304` unchanged. If controlled OS storage access, crash-safe reopen or exclusive writer coverage cannot be proven, return HOLD. No host commands/permission changes, release retry/tag edits, Stripe, provider or learning.

**Writer-exclusion fixture review: RELEASE HOLD; READ-ONLY HOST PREFLIGHT GO.** Exact `dec05f42d19c6a38048180983d83976bab6edf7b` changes only release test fixture and ops QA documentation; 57 passes reported, zero skips. Protected evidence: 6,022 bytes, SHA-256 `41a98c81dd55396761c0e3ad10c723cd2648b427ef57be58fcd59636cefe5b64`, original tooling folder and named grants independently verified. Cooperative admission and SQLite writer reservation fail to block unmanaged direct writes after controller death and during reopening. [Viber 7664270799](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664270799) authorized metadata-only inspection, completed below. Existing `ops.release.code_only`; release HOLD and Stripe HOLD persist.

**Read-only writer inventory: COMPLETE; RELEASE HOLD.** On Dec 12 both hosts reported the exact `release/2026.12.12-3` identity. Same-account operator/web writes and directory replacement rights are not fenced. The VM payment timer was enabled; unmanaged, privileged and external coverage is incomplete. The existing normal-worker homepage/health procedure has no write-denied guarantee. No SQLite connection, application HTTP request or runtime mutation was made. See the [existing release QA ledger](https://github.com/pzg8794/MLADIS/blob/review/ops-release-logout-frontend/docs/qa/ops.release.code_only.md#read-only-writer-inventory). Protected Drive archive: 12,292 bytes, SHA-256 `d66a1bc1ff849325b6390e5613b0556a01588c494a44090df984bc551417bc28`; same five named users. Independent review only; separately authorize any control implementation.

**SQLite diagnostic independently reviewed; RELEASE HOLD maintained.** Candidate `2e37553ad3780eea8c4e8f10bdfde5b5a56ee11a` adds tests only to `test_code_only_release.py`; 49 final cases reported passing. Protected 6,027-byte archive SHA-256 `14f2be3d518b379013bc4e7cc3130f91fd27d4a192d6a9c97d66db7de1cee58f` and restricted folder/five grants verified. WAL and checkpoint can change raw bytes independently of logical record changes; snapshots detect persistent changes but cannot attribute writer or transient edit. **Next bounded LOCAL GO** [7664011512](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664011512): writer-exclusion feasibility and race tests on disposable fixtures, documentation only if a robust mechanism is not feasible. Exact diagnostic base `2e37553`; actual release runner base `0052f73`; accepted app `3853304` unchanged; current serving baseline `release/2026.12.12-3`. No live preflight, tag change, deployment, provider, learning, FAQ or Stripe. Future runtime actions require a separate review.

**Historical Viber gate: RELEASE HOLD; LOCAL GO for SQLite preservation diagnosis only.** [Viber decision 7663732277](https://github.com/pzg8794/Viber/issues/3#issuecomment-7663732277) supersedes prior release execution GO after bytewise SQLite SHA drift was found before activation and on unchanged production VM. Start from exact tooling `0052f73dadf872855fac8794df1850747a89a8e0`, keep app `38533041309454dc71e744d3682032f4727e8140` unchanged, current baseline `2026.12.12-3` and immutable attempt tag `2026.12.12-4`. Existing feature `ops.release.code_only`: reproduce drift and test a fail-closed logical/integrity preservation check with disposable SQLite WAL/concurrent-write fixtures; preserve 0600 private backups and the strict runtime architecture. If release effect cannot be distinguished safely, return HOLD and proof of limitation; no loosening byte gate without independent review. No local/VM runtime access, new tags, FAQ/provider, learning or Stripe. This is not RELEASE GO.

**SQLite preservation investigation: test-only PASS; RELEASE HOLD.** [Candidate `2e37553`](https://github.com/pzg8794/MLADIS/commit/2e37553ad3780eea8c4e8f10bdfde5b5a56ee11a) changes only `test_code_only_release.py`. A WAL commit changed logical data while the main-file SHA matched; a checkpoint then changed bytes without another logical change. Consistent snapshots detected persistent row/schema drift and rejected integrity, lock and deadline failures, but identical SQL from different actors produced identical deltas. Reverted committed changes can also disappear from endpoint snapshots. **Do not replace the existing gate.** Require a proved writer-free interval or complete independent provenance before retry. 12 new tests and 37 existing tests passed, zero skips. No live contact; no writer or historical cause inferred. Protected QA: `ops.release.code_only-2e37553-sqlite-preservation-qa.zip` (6027 bytes; SHA-256 `14f2be3d518b379013bc4e7cc3130f91fd27d4a192d6a9c97d66db7de1cee58f`); existing tooling folder, five named users.

**Writer exclusion feasibility: LOCAL PASS, RELEASE HOLD.** [Exact candidate `dec05f4`](https://github.com/pzg8794/MLADIS/commit/dec05f42d19c6a38048180983d83976bab6edf7b) changed only focused tests and the existing release QA document. Eight new and 49 existing tests passed (zero skips). Durable close/drain blocked cooperating late jobs and a held SQLite reservation blocked same-inode writers. Direct unmanaged writes were possible after SIGKILL and during reopening. Require complete write/replace access controls and proof of write-denied private readiness; current live runner has neither proof. Expect an approved maintenance window for any eventual execution. No live preflight, retry, deploy, tags or Stripe. Protected QA: `ops.release.code_only-dec05f4-writer-exclusion-qa.zip` (6022 bytes; SHA-256 `41a98c81dd55396761c0e3ad10c723cd2648b427ef57be58fcd59636cefe5b64`).

**Provider-prompt attempt: LOCAL ROLLBACK VERIFIED; PRODUCTION NOT ACTIVATED.** `release/2026.12.12-4` annotated object `a616ca4655c28f2ab4c85d322e13b004d67a1099` peels to manifest-only deployment `2c1efdbe647c0f1978f47fa6e1b0cda183ae8ecf`. Both fresh protected backups passed before local forward activation. The local post-check found SQLite file-hash drift; drift was also present before activation and on the untouched VM. The writer and logical data impact are unverified. Stopped before production, verified another local private backup, and rolled back code only. Both health checks, exact released sources/modes, served bundles, local owner edits and clean journals verified. No database restored. Responsive smoke for this successor was not run. **HOLD; no tag reuse, live agent POSTs, provider, learning, financial, FAQ or Stripe work.** Protected QA: `public.agent.payment_guidance-release-2026.12.12-4-rollback-qa.zip` (3103 bytes; SHA-256 `ec9c830a8b7d1892e8267400927d39da40d09e86ff97e88e8428d6a911278514`).

**Serving increment: setup/fallback CLOSED.** Under [Viber GO 7661719763](https://github.com/pzg8794/Viber/issues/3#issuecomment-7661719763), exact app `e84663cd057e38e6cfe0cbb9831913ea13e58cac` and mode-preserving tooling `3dc2ceb577ee5f0de841fffcf882472ea8bf156f` shipped as metadata-only successor `release/2026.12.12-3` (annotated object `4035306649a0387d9345b4e84707c2d8344559c2`). Rollback is `release/2026.12.12-2` / `4438f31ad361ef70b193bbb2ced890687f4ffba8`.

Both fresh private backups passed SQLite integrity and media checks before either activation. Health, exact 210-path contents/modes, unchanged served bundles, existing local edits and clear journals passed. Chromium read-only checks passed 24/24 across home, all three stays, and each agent sign-in handoff on both hosts at 1440/834/390. No live agent POST, provider, booking, mail, payment or Stripe action. Live reply behavior was deliberately not tested. The broader booking/payment and agent P1 acceptance remain open. **Stripe HOLD.**

Protected evidence: `public.agent.payment_guidance-release-2026.12.12-3-live-qa.zip` (2,431,028 bytes; SHA-256 `d5aaf2c8de30149ff5e04188fe4b2ea55c3b3a7d489e31129691ae221f6f2abc`). Drive confirmed the existing QA parent and five matching named-user grants.

**Previous increment: recovery help CLOSED.** Under
[GO `d4147d0`](https://github.com/pzg8794/MLADIS/commit/d4147d0239dc830922809c1e354a069057eab42d),
recovery app `df5fb66` and tooling `64d2222` shipped as metadata-only successor
`release/2026.12.12-2`; rollback is `release/2026.12.11-4`. Both environments
passed the real 1440/834/390 support-help, rejected sign-in, valid synthetic
retry and CSRF logout checks. Protected QA evidence and the original rolled-back
record are retained. See the
[release tooling record](https://github.com/pzg8794/MLADIS/blob/review/ops-release-logout-frontend/docs/qa/ops.release.code_only.md#recovery-help-release-closeout).
Full operational acceptance still requires the reviewed quote to paid-stay
and cancellation journey, matching staff/financial state, and the role checks
above. Do not let the separate Stripe HOLD stop unrelated approved work.

---

## Status legend

| Status | Meaning |
| --- | --- |
| Done | Completed and supported by a repo-safe document, private Drive record, or live-system confirmation. |
| In progress | Started, partially completed, or waiting on an external response. |
| Todo | Not completed yet. |
| Deferred | Intentionally postponed until a safer dependency is ready. |
| Blocked | Cannot move until a dependency is completed. |

---

## 1. Business / legal foundation

| Priority | Item | Status | Evidence / notes |
| --- | --- | --- | --- |
| High | Form MLADIS LLC | Done | NY domestic LLC approved/issued on 2026-06-03. |
| High | Archive formation confirmation | Done | Stored in private business records. |
| High | Archive filing receipt and Articles packet | Done | Stored in private business records. |
| High | Capture filing receipt details | Done | DOS ID and filing details recorded in repo-safe business docs; official packet kept privately. |
| High | Apply for EIN through IRS | Done | EIN issued on 2026-06-03; exact value/CP 575 letter stored privately. |
| High | Save EIN confirmation letter in secure records | Done | Private Drive vault only. Do not copy into GitHub. |
| High | Draft operating agreement | Done | Governance package prepared. |
| High | Sign operating agreement | Done | Executed by Piter on 2026-06-03. |
| High | Sign initial written consent / member resolutions | Done | Executed by Piter on 2026-06-03. |
| Medium | Archive Diana contractor agreement | Done | Archived in private/source business records. |
| Medium | Prepare Diana operations acknowledgment | In progress | Piter/MLADIS-signed copy exists; Diana signature/acceptance remains pending unless later confirmed. |
| Medium | Prepare B-1 business visitor process package | Done | Prepared for future planning; not a guarantee or substitute for legal advice. |
| High | Start Queens/NY publication process | In progress | **Weekly (The Forum, Queens designated):** Patricia confirmed $375 (6 weeks + affidavit); CC auth form submitted 2026-06-19; draft run dates 06/11–07/16; payment/launch confirmation still pending. **Daily (NY Daily News):** Order 87497 approved, $235, first run 2026-06-10 — already running. Total spent: $610. |
| High | Complete NY publication requirement | In progress | NY Daily News (daily) running since 2026-06-10. The Forum (weekly) pending Patricia's payment confirmation. Need both papers to run 6 weeks, then collect affidavits of publication. |
| High | File Certificate of Publication with affidavits | Todo | Do after newspaper affidavits are received. |
| Medium | Evaluate BOI requirement status periodically | In progress | Current private tracker says domestic LLCs were exempt under 2025 interim final rule as reviewed on 2026-06-03; re-check before relying on it for future deadlines. |

---

## 2. Money infrastructure / finance operations

| Priority | Item | Status | Evidence / notes |
| --- | --- | --- | --- |
| High | Prepare bank account opening packet | Done | Packet exists; safe version does not include EIN/SSN/bank numbers. |
| High | Open MLADIS LLC business checking account | In progress | Mercury application submitted 2026-06-19, in review (~1 business day to approval); required documents provided. Also required to clear Airbnb payout setup. |
| High | Resolve Stripe account status requirement (valid bank account) | Done | SoFi bank account (••••0925, routing 031101334) added as USD payout destination on 2026-06-19; Stripe account status shows no active tasks. |
| High | Complete Stripe account settings | Done | 2026-06-19: Tax details set to Company/Single-member LLC/MLADIS LLC/EIN; Branding updated (connected-intelligence logo, #0f172a navy + #14b8a6 teal); Customer emails confirmed (reply-to garcp37@mladis.com); Payment methods: ACH Direct Debit + Bank Transfers enabled (15 total); Account status clean; Checkout styling button updated to #14b8a6. |
| High | Separate MLADIS income from personal funds | In progress | Stripe payouts now route to SoFi business account (••••0925); Mercury LLC business account pending approval — once active, evaluate routing Stripe payouts to Mercury instead. |
| High | Use business account for direct-booking income, deposits, refunds, expenses, software, hosting, ads, repairs, and cleaning | Blocked | Requires business account and reconciliation process. |
| Medium | Keep reserve for refunds, chargebacks, and deposit timing | Todo | Add once bank account exists. |
| Medium | Export monthly bank statements to private records | Blocked | Requires business account. |
| Medium | Reconcile bank, payment processor, and booking records monthly | Blocked | Requires business account/payment processor flow. |
| Medium | Create bookkeeping starter chart of accounts | Done | Draft chart prepared; review with CPA before tax filing. |
| Medium | Implement bookkeeping system | In progress | Owner started a bookkeeping/booking system; final cleanup should align with MLADIS OOP Finance/Booking architecture. |
| Medium | Confirm tax/accounting treatment with CPA | Todo | Needed before first tax filing. |
| Medium | Confirm sales tax, hotel occupancy, short-term-rental, and local compliance obligations | Todo | Needed before direct bookings go live outside Airbnb. |
| Medium | Prepare financial forecast and business plan | Todo | Needs booking revenue, expenses, occupancy, and use-of-funds assumptions. |
| Medium | Build lender/grant/investor data room | Todo | Use funding-readiness checklist after bank/bookkeeping are further along. |
| Low | Register SAM.gov / UEI | Deferred | Do only if a federal grant/contract target is selected. |
| Low | Evaluate MWBE or other NY incentives | Deferred | Revisit after money infrastructure and records are stable. |

---

## 3. Platform account migration / business identity

| Priority | Platform / area | Status | Notes |
| --- | --- | --- | --- |
| High | Airbnb W-9 / tax profile | In progress | Business W-9 submitted; validation pending. Payout method still depends on LLC bank account. |
| High | Airbnb payout method | Blocked | Requires MLADIS LLC bank account. |
| Medium | Airbnb display/preferred name | Done | Preferred name set to MLADIS LLC. |
| Medium | Squarespace WHOIS registrant | In progress | WHOIS organization updated; confirmation/billing details still need final check. |
| Medium | Squarespace billing contact | Todo | Update billing name/contact when safe. |
| Medium | Cloudflare account name | Done | Account renamed to MLADIS LLC. |
| Medium | Dropbox Sign company name | Done | Company name set to MLADIS LLC; free-tier limits remain. |
| High | MLADIS Django SiteSettings | Done | Live DB site name/contact email updated to MLADIS LLC / MLADIS email. |
| High | Google Workspace organization name | Done | Workspace profile name set to MLADIS LLC. |
| Medium | Google Workspace Business Standard trial/storage | In progress | Trial active; document user/storage policy before adding relatives/non-business users. |
| Medium | Google Workspace aliases/groups | Todo | Prefer aliases/groups for admin@, billing@, support@, bookings@, legal@, finance@, tech@ when possible to avoid unnecessary paid seats. |
| Medium | Meta Business Suite | Done | Business portfolio renamed to Meta-accepted title-case form. |
| Medium | Facebook Page | Done | Page renamed, bio/about/contact and cover updated; WhatsApp remains pending phone verification. |
| High | Google Cloud/GCE ownership and billing | Deferred | Keep current working production VM stable; migrate only with export, smoke test, rollback path. |
| High | GitHub ownership/protected branches/secrets | Deferred | Preserve current access; document MLADIS-controlled admins and CI/deploy secret path later. |
| High | OAuth provider app ownership | Deferred | Do not change until callback inventory and auth smoke tests are ready. |
| High | Payment platform ownership/webhooks | Deferred | Do after bank account, reconciliation, webhook checks, and rollback plan. |
| Medium | Ring/property security systems | Deferred | Do not migrate until access/smoke test path is clear. |
| Low | Legacy GoDaddy domains/hosting | Deferred | Review after app and domain strategy are stable; do not cancel without exports and dependency check. |

---

## 4. Documentation and architecture alignment

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| High | Document MLADIS universe / neuron architecture | Done | See `docs/architecture/0001-mladis-universe-neuron-model.md`. |
| High | Build owner-only Operations Workboard MVP | In progress | `Operations.WorkItem` model/API/UI exists at `/ops/workboard/`; continue search/filter and broader seed coverage after MVP verification. |
| High | Prototype Gentelella v4 full-site rebrand | In progress | See `docs/architecture/0003-gentelella-v4-full-site-rebrand.md`; old port `8010` preview is retired, and active rebrand testing uses the canonical launcher/local origin. |
| High | Create master TODO / roadmap | Done | This file. |
| High | Update business blueprint statuses | Done | `docs/business/MLADIS_BUSINESS_BLUEPRINT.md` refreshed with latest status sweep. |
| High | Update README to describe MLADIS as universe / connected intelligence platform | Done | README now links to architecture and roadmap. |
| High | Stop describing MLADIS as only Airbnb/vacation-rental work | In progress | README/business docs improved; remaining old app/folder names stay during transition. |
| Medium | Document Google Workspace/storage/business-infrastructure setup | Todo | Capture plan, users, storage policy, aliases, and private records strategy. |
| Medium | Document Pyramid storage design | Todo | Need practical schema/folder/index/archive/evidence plan. |
| Medium | Document Finance neuron design | Todo | Define Transaction, Expense, Revenue, Deposit, Refund, Payment, Invoice, Receipt, Ledger, TaxRecord. |
| Medium | Document Booking neuron cleanup plan | Todo | Map current Django objects to Booking.Resource, Request, Reservation, Availability, Maintenance, Policy. |
| Medium | Document FairAgent/Fairgent design | Todo | Define code name vs UI/brand name and fairness-aware action rules. |
| Medium | Document Research migration plan | Todo | Map Quantum MAB, EQUITAS, AI fairness, datasets, papers, and experiments into Research neuron. |

---

## 5. Core re-architecture foundation

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| High | Preserve current live booking app while re-architecting | In progress | Avoid risky rewrites until clear migration path exists. |
| High | Create/formalize `core.Neuron` | Todo | Base reusable intelligence structure. |
| High | Create/formalize `core.Artifact` | Todo | Evidence/output/file abstraction; artifacts are not neurons. |
| High | Create/formalize `core.ValueObject` | Todo | Money, TimeWindow, Address, Contact, etc. |
| High | Create/formalize `core.Event` | Todo | Cross-neuron communication without improper inheritance. |
| High | Create/formalize `core.Registry` | Todo | Track neurons, artifacts, product expressions, and references. |
| Medium | Define composition notation in code conventions | Todo | `Neuron [uses: OtherNeuron]` should map to services/references/adapters. |
| Medium | Define singular naming rules in code conventions | Todo | Domain objects singular; plural only for collections/routes/UI sections. |

---

## 6. Booking neuron

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| High | Keep current reservation/customer/admin workflows usable | In progress | Existing Django app remains operational path. |
| High | Map current `BookableItem` to `Booking.Resource` | Todo | Preserve behavior while reducing rental-specific naming in reusable layers. |
| High | Map current inquiry/reservation logic to `Booking.Request` and `Booking.Reservation` | Todo | Need clear distinction between request, offer, reservation, and financial event. |
| High | Map calendar/blocks/pricing to `Booking.Availability` and `Booking.Policy` | Todo | Admin calendar exists; OOP cleanup still pending. |
| High | Build `Booking.Maintenance` | Todo | Required fields: title, cost, time, pictures; types: Cleaning, Repair, Inspection, Readiness. |
| Medium | Connect Booking maintenance costs to Finance expenses | Todo | Use Finance.Transaction.Expense reference/event. |
| Medium | Connect maintenance pictures/reports to artifacts and Pyramid evidence | Todo | Avoid storing evidence only as loose uploads. |
| Medium | Generate maintenance report/bill/tax-support packet | Todo | Future formal document generation. |
| Medium | Improve mobile-friendly operator workflow | Todo | Needed for property managers/cleaners on phone. |
| Medium | Keep calendar/admin docs updated | In progress | Existing admin calendar doc covers current behavior. |

---

## 7. Finance neuron

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| High | Define Finance neuron design doc | Todo | Must guide payments, deposits, invoices, receipts, bookkeeping, taxes. |
| High | Define `Finance.Transaction` | Todo | Parent for Payment, Deposit, Refund, Expense, Revenue, Transfer. |
| High | Define `Finance.Invoice` and `Finance.Receipt` | Todo | Current Invoice exists in booking app; future home should be Finance. |
| High | Define `Finance.Ledger` and `Finance.TaxRecord` | Todo | Needed before direct-booking/tax automation matures. |
| Medium | Map current `DamageDeposit` to Finance concepts | Todo | Current deposit admin workflow exists; architecture mapping pending. |
| Medium | Map current `Invoice` to Finance concepts | Todo | Avoid Booking owning too much finance logic long-term. |
| Medium | Design reconciliation process | Todo | Bank/payment processor/booking records monthly. |
| Medium | Payment processor integration expansion | Deferred | Do only after bank and reconciliation plan are stable. |

---

## 8. Pyramid memory / records / evidence

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| High | Define Pyramid storage plan | Todo | Replace generic “data lake” thinking with MLADIS Pyramid. |
| High | Decide DB vs Pyramid responsibilities | Todo | DB = operational source of truth; Pyramid = memory/evidence/archive/search/intelligence. |
| High | Define JSON schema conventions | Todo | Need stable naming, metadata, references, privacy levels. |
| Medium | Define evidence packet structure | Todo | Useful for maintenance, legal/property, taxes, research, customer issues. |
| Medium | Define artifact metadata structure | Todo | Documents, pictures, receipts, reports, datasets. |
| Medium | Define backup/sync policy | Todo | Private records in Drive, code-safe trackers in Git, future object storage as needed. |
| Medium | Connect Pyramid to Booking, Finance, Research, FairAgent | Todo | Use events/references/services. |

---

## 9. FairAgent / Fairgent

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| Medium | Decide final brand/code naming | In progress | `FairAgent` for code/domain; `Fairgent` may be UI/brand name. |
| Medium | Define FairAgent.Context, Policy, Decision, Explanation, Action, Audit | Todo | Must not become generic chatbot wrapper. |
| Medium | Connect FairAgent to Pyramid evidence | Todo | Explanations/actions need grounding and audit trail. |
| Medium | Use FairAgent first in high-impact workflows | Todo | Property management, finance, customer decisions, student/education, research fairness. |

---

## 10. Research neuron

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| Medium | Create Research neuron design doc | Todo | Structure: Question, Project, Experiment, Dataset, Model, Result, Publication, Review. |
| Medium | Map Quantum MAB work into Research.Project/Experiment/Model/Result | Todo | Preserve existing paper/project logic. |
| Medium | Map EQUITAS / AI fairness work into Research and FairAgent | Todo | Keep fairness architecture consistent. |
| Medium | Define research artifact handling through Pyramid | Todo | Papers, datasets, figures, logs, results, notebooks. |
| Low | Build research dashboard/product expression | Deferred | After core Research/Pyramid structure is defined. |

---

## 11. Education, Fitness, Portfolio neurons

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| Low | Education design doc | Todo | Course, Lesson, Assessment, Accommodation, StudentRecord, Reflection, PortfolioArtifact. |
| Low | Fitness design doc | Todo | Routine, Session, Nutrition, Progress, Condition, Recommendation. |
| Low | Portfolio design doc | Todo | Identity, Project, Experience, Credential, Publication, Showcase, Narrative. |
| Low | Connect Education/Fitness/Portfolio to Booking/Finance/Pyramid/FairAgent | Deferred | After Booking/Finance/Pyramid base is stable. |

---

## 12. Frontend / admin / UX

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| High | Keep current Django admin usable | In progress | Existing admin controls remain primary operational surface. |
| High | Continue modern frontend/dashboard direction locally first | In progress | Do not replace live site until local version is polished/tested. |
| High | Make frontend nav auth-aware | Todo | Account page showed signed-in info while menu still showed Sign in. |
| Medium | Improve modern homepage/dashboard layout | In progress | Soft UI / SaaS direction started. |
| Medium | Improve admin command center | In progress | `/ops/admin/` route/page work started; needs local/live verification. |
| Medium | Verify reports UI | In progress | Search/chips/chart cards/expand/highlight should stay tested. |
| Medium | Verify homepage motion | In progress | Motion CSS/JS should remain functional with no console errors. |
| Medium | Maintain admin branding | In progress | MLADIS Admin header, CSS, quick links, brand assets. |

---

## 13. Live deployment / release checklist

Run before serious deploys:

```bash
cd /home/pitergarcia/airbnb_agent
source .venv/bin/activate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart mladis
sudo systemctl status mladis --no-pager
```

| Priority | Item | Status | Notes |
| --- | --- | --- | --- |
| High | Do not deploy if `python manage.py check` fails | Active rule | Capture logs and stop. |
| High | Do not deploy if migrations fail | Active rule | Capture logs and stop. |
| High | Do not deploy if `systemctl status mladis` shows failed after restart | Active rule | Capture logs and stop. |
| Medium | Keep runtime backup before sync | Active rule | Deployment script should backup SQLite/media/runtime state. |
| Medium | Confirm live admin login after deploy | Todo per deploy | Manual/browser check. |
| Medium | Confirm calendar after deploy | Todo per deploy | Range select, auto-submit, loading links, bulk/selection actions. |
| Medium | Confirm reports after deploy | Todo per deploy | `/ops/reports/`. |
| Medium | Confirm homepage after deploy | Todo per deploy | motion.css/motion.js and console. |
| Medium | Confirm chatbot/AgentFAQ after deploy | Todo per deploy | AgentFAQ admin exists; runtime behavior still should be smoke-tested. |

---

## 14. Deferred transfer backlog rule

Do not transfer, cancel, downgrade, rotate, or reconfigure external services while the MLADIS web application is still being stabilized unless Piter explicitly approves that exact action in the current thread.

When resumed, transfer one service at a time:

1. Record current owner/login/billing/admins.
2. Export screenshots/settings/receipts privately.
3. Add MLADIS-controlled identity before removing personal access.
4. Verify login from MLADIS identity.
5. Transfer ownership/billing.
6. Rotate secrets only after ownership is confirmed.
7. Run service-specific smoke test.
8. Record rollback path and monitor 24-72 hours for production/payment/DNS/OAuth/email changes.
9. Update this roadmap and private evidence records.
