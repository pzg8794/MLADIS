# Settings | ops.settings.workspace

## Business Profile | ops.settings.workspace.business_profile

- Application branch: settings/business-profile at de9664080a3f58362efb13865dbe4a2c765b6a25. Canonical local ce7cf78f0395acb5442ff0b838e02d5465f68d5a. Local only.
- Structure: keep one Settings family. A page has a stable ID, a short-lived settings/<page> working branch and a pinned QA reference. Integrate verified changes into the shared codebase before branching the next page. No separate copies of SiteSettings or secrets in Git.
- CHECK: June 13 Settings archive SHA-256 673db953456fba138614713f2b4af67600c5bb137179207d5e3636764ab759ac contains eight sibling panels, not a standalone Business Profile image. BusinessProfileTab at 0a3a0ca provides the original business grid, logo and side column.
- RESTORE: /ops/settings/ > Business Profile. SiteSettings via Django ModelForm, permission, CSRF, timestamp compare-and-write and transactional Django history. Only business name, contact email and public address are writable; the current logo, server language and timezone are read-only. No invented legal, phone, billing, storage or service-health data. Other panels not qualified by this pass.
- TEST: isolated Django bookings.test_business_profile, bookings.test_sidebar and bookings.tests.OpsRoutePermissionRegressionTests 14/14. Node layout and domain 35/35. After mobile tab wrapping, profile + navigation 5/5. Real synthetic submit, public API readback, discard, switching tabs, navigation persistence and fit at 1440/834/390. Invalid, stale, CSRF and staff without permission rejected. No live profile changes. Change history link rendered; destination not browser-tested.
- LOCAL: Django check + health OK. Signed-in Codex tab renders controls. JS SHA-256 14e94789b74486a1ad343f2e340a6ce1c6c298b722dc609167d1847145802534; CSS 52ffc7b40c90572127713070b893a85081610766815c4059cff66b5aff34e41f. Existing owner changes preserved. No migration, production deployment or provider changes.
- Evidence key: ops.settings.workspace/business-profile/de9664080a.zip (synthetic screenshots + result.json); SHA-256 78a4a28d6ef7956437cd293f47301e0bb823dfd82b320e1d633acf9b7a615930.

## Branding | ops.settings.workspace.branding

- settings/branding source 19d9fbc24922d2bf37c089b938cd1e889c6a67b8; canonical local 54cb81eb329583d19e7c559c63dc4177fd6f9bdd. No production deployment.
- ops.settings.workspace.branding: June 13 assets, palette, typography and previews. Existing SiteSettings and SiteContentBlock; CSRF, staff permission, stale edit protection, admin history.
- 15/15 Django/browser and 35/35 Node. Isolated 1440/834/390 uploads, discard, save, navigation, favicon removal, guest dark logo and rendered CTA color and heading font. Canonical health, bundles and signed-in view verified.
- Recovered Settings_Mock-Jun 13 12_40_13 AM and 0a3a0ca. Canonical branding data untouched; uploaded images become PNG. Email/social are samples, not messages or posts. Environment reports configuration, not uptime. Initial missing icon import and browser test context corrected before passing rerun. No migration drift.
- Protected synthetic QA: ops.settings.workspace/branding/19d9fbc249.zip SHA-256 b0c33c1acb68669b4d218e232bf3187dc6c2b94f095c77e8181ff45701ea33cf.

## Booking Defaults | ops.settings.workspace.booking_defaults

- settings/booking-defaults source 4f3345ec3ac7c06323bf74fedd733fdf9a9c542c; canonical local 67f22e8f9633daf8cfac798bedbc6b624dc616f8. No production deployment.
- ops.settings.workspace.booking_defaults: homepage stay + staff email preference; real policy, deposit, capacity, blocks and pricing sources. No new booking or financial rules.
- 23/23 Django/browser, 35/35 Node; isolated 1440/834/390 save, discard, navigation, inactive stay and stale edit rejection, public selection and linked routes. Local signed-in view and asset parity verified.
- June 13 design (2). At 834 the sixth tab overflowed on first run; enabled wrapping and reran successfully. Instant confirmation, percentage refunds, automatic buffers and unsupported length controls are not implemented or simulated. Terms links and calendar management remain authoritative. No schema or owner setting changes.
- Protected synthetic QA: ops.settings.workspace/booking-defaults/4f3345ec3a.zip SHA-256 2b384d1babb271bf78e3dddc4e7d6190600833c5777d570a7ec4c4a526ae2fae.

## Finance and Deposits | ops.settings.workspace.finance_deposits

- settings/finance-deposits source 624a63ec9866ba41df1089bf15ebcdd0b631f46b; canonical local 053657d130557a8eff16482063f6a321ed1b77e1. No production deployment.
- ops.settings.workspace.finance_deposits: June 13 layout, permission-checked fixed deposit defaults, ledger periods, direct CSV and separately sourced owner-only Airbnb Paid totals.
- 60/60 Django and browser tests, 35/35 Node tests. Save, discard, persist, reporting periods, export at 1440/834/390; permission, stale revision, quote snapshot and protected content tests. Local signed-in readback and bundle parity passed.
- No live payments. Provider status is configuration only. No tax, refund, fee, transfer or scheduling rules inferred from mock values. No schema change; preserved owner work.
- Protected synthetic QA: ops.settings.workspace/finance-deposits/624a63ec98.zip SHA-256 7740d4c6b8db7270e12ba9a558d0f4ad1d9ccd6089fa39568e2774a110e3d9b1.

## Notifications | ops.settings.workspace.notifications

- settings/notifications source 27a4f97a1ebd4d2e730d92e674669c61285a5747; canonical local 1f7279fa99e1a33d2c59473a786945e50c4c1f7c. No production deployment.
- ops.settings.workspace.notifications: June 13 channel layout, shared request email switch for guest and staff, recipient count and 7-day outcomes. Owner notes, not implemented: version Settings data by section with explicit Git publication, not just code branches. Revert changes selects a prior Git revision. Restore defaults targets the most recent Settings release explicitly designated stable/default by the owner, pinned by tag and SHA, never branch HEAD or factory values. If none is designated, do not restore. Preview the scoped diff, require permission and revision checks, preserve history by recording a new revision, and exclude secrets.
- 65/65 Django/browser and 35/35 Node passed. Isolated 1440/834/390 save, discard, cross-tab sync, navigation and persistence. In-memory mail, permission, stale edit, scope, redaction and test exclusions checked. Local signed-in readback and bundle parity verified.
- Initial synthetic activity fixture omitted required dates; corrected before full rerun. No real mail. Sent is recorded status only. Push, SMS, WhatsApp, quiet hours, template editing and escalations are not implemented.
- Protected synthetic QA: ops.settings.workspace/notifications/27a4f97a1e.zip SHA-256 9f0539089dc50b47c630f3edbc2e9676a67633b6264bc6d461da04115fc920a8.

## Operator notifications | ops.settings.workspace.notifications

- settings/notifications source 3ea66d8e25f1da0675dc309c1d593686191a99fc; canonical local c3edd6e49ccfe09bbc1329f1744cc2d37cf00557. No production deployment.
- ops.settings.workspace.notifications: staff inbox, personal topics, quiet hours, push and phone queue, one-time reminders. PARTIAL: approval, real device delivery, recipient groups, escalation and channel templates outstanding. Other Settings gaps audited in QA.
- 73/73 Django and Chromium tests, 35/35 frontend. Responsive 1440/834/390 inbox, quiet hours, preferences and persistence; Chromium synthetic push displayed; real encrypted request with intercepted network; SMS and WhatsApp simulated only. Local bell test removed. No registered local device or external delivery proof.
- Notifications remain PARTIAL. No paid service or phone sender enabled. No Linux deployment.

### Operator instructions

- Use Notifications > My staff notifications. Save my alerts is per operator; the existing Save changes for request email affects both staff and guests. Test my alerts creates a private inbox item and queues registered devices only. Self-reminders are not role escalations.
- Device enrollment is optional and origin-specific. In a supported browser use Enable this device, grant notification permission, test, then check both the device and Refresh status. Disconnect before sharing a device. External payloads only identify the category. Local key: owner-only ~/.mladis-notifications/push.pem. Never publish private keys, phones, endpoints or credentials. Only explicitly listed push authorities accepted.
- Local LaunchAgent com.mladis.operator-alerts runs the canonical venv Python with manage.py dispatch_operator_alerts every 60 seconds while logged in; two exit-0 runs observed. To pause, boot out that job; bootstrap the existing user plist to restore. A paused or sleeping Mac is not a server. Requests older than 24 hours skip external dispatch. Ambiguous sends become uncertain; inspect before retry. No automatic replay or delivery confirmation.
- SMS/WhatsApp require owner approval first. Local worker explicitly sets MLADIS_ALLOW_PAID_NOTICES=no. Only after approval: provision verified opt-in destinations MLADIS_ALERT_PHONE_<user id>, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_SMS_FROM or TWILIO_WHATSAPP_FROM plus approved TWILIO_WHATSAPP_CONTENT_SID with one variable. Web and worker require matching bindings. Never use guest records. No account or charge authorized.
- Backup before additive migration 0035: protected runtime archive SHA256 dd2dd61695503add61da4d356920178b4a62e482abc89f19d3833fdb79f2b21e; SQLite integrity OK at 0034. No local media directory. Rollback: stop worker, retain notification tables and private key; revert code to prior integration 1f7279f without overwriting newer data or owner edits.

### June 13 control audit (source and visual comparison, not production verification)

- Business Profile: no separate June 13 image. Name, public address and email save. Timezone, language, legal contact details and other company fields are not editable here.
- Branding: asset uploads, font and palette changes work. Button preview is not a full style editor. No email template publication or social publishing.
- Booking Defaults: featured listing and staff/guest request email save. Duration, arrival/departure, occupancy, instant booking, sources, cleaning buffers and seasonal rules are readouts or links, not rule editors. Do not enforce example values.
- Finance & Deposits: fixed deposit, period summaries and CSV work. Hold duration, refund conditions, tax, invoice defaults, fees, payout schedules and provider management are not editable here. Do not infer prices or initiate transfers.
- Rules & Guest Documents and Providers & Access: information panels plus external admin links, not dedicated inline editors. June 13 FairAgent, Knowledge Base, Roles & Access and Integrations designs do not have equivalent complete Settings tabs.
- Notifications: personal topic selection, delivery queue, quiet hours, prefix templates and one-time reminders are implemented. Role group routing, editable channel bodies, multi-level escalation, provider delivery callbacks and live resource usage remain missing. Generic site health must not be reported as provider delivery.
- Cross-page: Settings data publication, revert to selected Git version, and restore to explicitly designated stable/default release are still pending. Code branch publication is not settings publication.
- Protected synthetic QA: ops.settings.workspace/notifications/3ea66d8e25.zip SHA-256 931850c6b86496ef49eca61a28deb0cbe4e26cf12ee95ff4aceedd80eb775410.

## Staff notification routing | ops.settings.workspace.notifications

- settings/notifications source f4493cf00613f10673f26f82e500246e2692cbf4; canonical local 4062faf461c4a4adfe415618c87743036a926675. No production deployment.
- ops.settings.workspace.notifications: versioned staff groups, event routes, four template editors, up to three escalation levels and personal 1/7/30-day analytics on canonical local. Manual office contact links only; no paid services.
- 75/75 Django + browser (1440/834/390), 35/35 frontend, build/check and migration drift passed. Separate real Chrome push 1/1: FCM 201, browser notification and signed displayed receipt. Codex pane staging endpoint rejected. Automated phone delivery OFF.
- Permission: bookings.change_sitesettings; routing versions are database revisions, not Git releases. Group membership confers no permissions. Active staff subscriptions apply. The minute worker checks unread visible originals up to 48h old and stops escalation on an original or escalated read. Delays are cumulative from original creation. Analytics include personal tests; displayed means browser confirmation, not a human read. No edits to transactional mail.
- Reproduction: synthetic staff in disposable headed non-incognito Chrome, loopback Django with test VAPID key, enable device, Test my alerts, dispatch_operator_alerts once, directly poll service worker getNotifications and API, assert same DB delivery displayed, disconnect. First private context denied; two premature browser waits contradicted by queued database state; initial real dispatch failed without recorded code. Fresh subscription passed with direct polling. Codex staging GCM endpoint remains blocked; no user device enrolled. Local minute worker exit 0. No customer messages.
- Local backup integrity OK before additive migration 0036; owner edits preserved. Local-only private contact.json supplies manual office links. Google Voice does not support automated bulk alerts; WhatsApp free service replies are not an unrestricted outbound alert service. No automated phone sends, provider callback or production verification.
- Protected synthetic QA: ops.settings.workspace/notifications/f4493cf006.zip SHA-256 46b3bab861948303af9b95522889fe095e9deea51cbd8eead8731dbe3cf29968.

## Phone delivery qualification | ops.settings.workspace.notifications

- settings/notifications source ec5cec4e2d09dd9d4680890e83f60ce4e2d4dc5c; canonical local 43faa9405d9e9dd806ceaf7a23966376850a7509. No production deployment.
- ops.settings.workspace.notifications: automated SMS and real WhatsApp delivery BLOCKED. Local opt-in WhatsApp STATUS replies only; no unsolicited sends. No Meta account changes, customer messages or paid services.
- 76/76 local Django + Chromium at 1440/834/390; 35/35 frontend. Signed webhook, duplicate, expiry and delivery state simulations only; no real phone delivery. Local health, JS/CSS parity and migration drift passed.
- Preconditions: the existing app offers no WhatsApp use case. Check a separate WhatsApp-enabled app and official same-number coexistence with the owner before connecting; never disconnect the existing Business app. Use a separate opted-in staff test phone and a reachable HTTPS callback. No public tunnel created.
- Configure MLADIS_WA_{BUSINESS_ID,PHONE_ID,FROM,VERSION,TOKEN,SECRET,VERIFY} privately on both worker and web; FROM in E.164, VERSION like v23.0; unique staff-owned MLADIS_ALERT_PHONE_<id>, no self-send. Paid switch must remain off. POST /api/ops/inbox/whatsapp/ accepts signed Meta messages for the bound account and number only. GET verification is disabled by default; keep challenge tokens out of logs.
- With WhatsApp enabled by that staff user, inbound STATUS within five minutes queues one text response containing unread count only. Dispatch within ten minutes, respecting quiet hours. No template or paid fallback; ordinary proactive alerts remain off. A signed correlated receipt, not HTTP acceptance, establishes reported delivery. Replies are not arbitrary two-way chat. Verify on both devices before closure.
- [Google Voice policy](https://support.google.com/voice/answer/9230450?hl=en) excludes scripted texts. Voice forwarding to email is an inbound possibility, not tested or configured. [Meta pricing](https://business.whatsapp.com/products/platform-pricing) distinguishes free service responses from outbound templates. Manual contact links are not delivery evidence.
- Protected synthetic QA: ops.settings.workspace/notifications/ec5cec4e2d.zip SHA-256 6ee9763b6d6835a335eca92bdd656fd4d02776a3fb478b89065aaaa3e3a44618.

## Twilio limited trial | ops.settings.workspace.notifications | 2026-12-19

- Twilio Limited trial: one SMS support sample to the verified business tester, console log Delivered (100 to 99 units). WhatsApp awaiting device opt-in. No paid activation or production deployment.
- 11/11 isolated Django operator-alert tests passed with simulated transports. Local health OK, paid worker flag off. Console sample is not MLADIS-to-handset verification.
- Unchanged local 43faa9405d9e9dd806ceaf7a23966376850a7509. SMS: Try out SMS > Customer Support / Chat > Logs > Reload logs. Do not repeat the sample. WhatsApp: verify enrollment in Connect to testing environment before one sample, then inspect logs. No guest destinations. [Trial templates and restrictions](https://www.twilio.com/docs/usage/trials) do not establish custom booking notifications.
- Restricted checkpoint: ops.settings.workspace/notifications/20261219T0749Z-twilio-trial.json SHA-256 13798b55419d70ae5a511910277dab467ed96d5718aa6fbb17571250f745c9f1.

## Trial transport checkpoint | ops.settings.workspace.notifications | 2026-12-19

- Twilio sandbox logs: verified tester inbound Received, return Read. Connection screen still requests linking. Prior SMS Delivered via console only. Neither is proof of MLADIS-originated delivery.
- Local qualification command b13a6908e1b52c35bbfc7ff2461c8800ba5a2691; 12/12 isolated Django tests with simulated transports. Awaiting trial authentication and WhatsApp ContentSid. No paid activation, worker change or production deploy.
- Use verify_trial_delivery in private local DEBUG settings with paid notices explicitly off. Requires private office binding and active matching Trial account. Pass the token via private prompt or stdin only. [SMS trial](https://www.twilio.com/docs/usage/trials/try-out-sms) accepts a fixed support template; [WhatsApp trial](https://www.twilio.com/docs/usage/trials/try-out-whatsapp) needs the trial sender and approved template. Correlate each outbound ID and destination; inspect logs after timeouts before retrying. Not a scheduled delivery path.
- Protected checkpoint: ops.settings.workspace/notifications/b13a6908e1-trial-checkpoint.json SHA-256 160e76d92d014da9b638e20cd212d2e0ffb7ce38cf03b2b3624db6f1286aff6d.

### December 19 | ops.settings.workspace.notifications | Local trial API
- Local Django to Twilio Trial SMS DELIVERED 08:05:06 UTC. WhatsApp join received (12300), automatic reply read; pairing screen still pending. MLADIS WhatsApp outbound NOT TESTED.
- Code eee3c0114e676d2f39ce83c1be43621f2a174b05; 12/12 isolated notification tests passed. No paid activation, guest sends or production changes.
- Initial SMS without From returned HTTP 403 / 572003. Follow the account console API example: verify_trial_delivery sms --sender <trial-number> with the existing private stdin binding. Verified resulting SMS by ID, outbound direction, account, sender and destination. Do not resend. Local health OK.
- Keep WhatsApp pairing open until the verified tester is linked; use only the trial ContentSid from the console and match the new outbound receipt. Neither trial is custom guest messaging.
- Restricted evidence: ops.settings.workspace/notifications/eee3c0114e-trial-delivery.json SHA-256 fd98359cba16d0a108f715a4e7e52097beaa69ce401bc5755b3bb079f7afe42b.

### December 19 | ops.settings.workspace.notifications | WhatsApp receipt
- WhatsApp pairing PASS. One local Django support template sent at 08:08:46 UTC; API and console SENT, no provider error. Handset delivery pending. Two earlier automatic replies excluded.
- Send revision 9bf9af28cd34d59ba4d378f199d9d6f6c858642c. Original SM-only validator rejected the valid MM receipt after submission. Corrected Trial.check_delivery verified the same outbound identity, office, sender and account by GET. Poll timed out without terminal delivery. Recheck the existing 03:08:45 EST console log entry; do not repeat the send.
- Verifier a04ac22e3fc13a0487b4f7e670249f2aac766742: 13/13 operator alert tests passed. No resend, paid activation or deploy.
- Restricted evidence: ops.settings.workspace/notifications/a04ac22e3f-whatsapp-trial.json SHA-256 5c0c01dd83387f6e49bab90312122e2472b9abf77db61a65faf5e1817a4a5ec9.

### December 19 | ops.settings.workspace.notifications | WhatsApp delivery closeout
- PASS: original local WhatsApp support trial message (08:08:46 UTC) advanced from sent to read. Console and local Trial.check_delivery agree; no provider error.
- Supersedes the pending status below. Matched the unique outbound MM support message for the verified office by send time, direction, account, sender, recipient and ID; excluded both automatic replies. The console entry at 03:08:45 EST showed Read after refresh. Earlier polling ended before confirmation; exact delivery time unknown.
- Verifier a04ac22e3fc13a0487b4f7e670249f2aac766742, read-only check 08:15 UTC. No resend, code change, paid activation or deployment. Trial template only.
- Protected evidence: ops.settings.workspace/notifications/a04ac22e3f-whatsapp-read.json SHA-256 440e69fed717db992da87e88ae433b935936e435ef264fc3cb19da564084f165.

### December 19 | ops.settings.workspace.notifications | Custom guest handoff
- Custom guest SMS and WhatsApp: staff-assisted preparation PASS in isolated Django. External app send and delivery NOT TESTED. Automated custom transport BLOCKED by trial template limits.
- Guests > Messages: staff with change permission select a channel for a unique international profile phone, review the recipient and text, attest channel consent, prepare, copy and open. Confirm the business account and paste/send manually. The audit records preparation, not delivery. Text is not added to launch URLs or event metadata. No phone consent inferred from email marketing. Stale, blocked, duplicate and Airbnb-linked records rejected.
- 341a4bae164e212fe0998175f98969ee88ca7af9: 35/35 passed including Chromium 1440/834/390. No customer contacts, paid activation or deploy. Reproduce with MLADIS_GUEST_BROWSER=1 and isolated QA paths in bookings.test_ops_guest_workspace, bookings.test_operator_alerts and bookings.test_notification_settings. First run caught an open identifier collision; renamed and reran. Development static root warning; Django check clean. External apps not launched.
- [SMS](https://www.twilio.com/docs/usage/trials/try-out-sms) and [WhatsApp](https://www.twilio.com/docs/usage/trials/try-out-whatsapp) trial receipts do not verify custom transport. Canonical site unchanged.
- Protected evidence: ops.settings.workspace/notifications/341a4bae16-assisted-guest-notices.zip SHA-256 12f530d9a75dcf1d804e6979f1658f214466f88a28e0cf74468282b2523f2e50.

### December 19 | ops.settings.workspace.notifications | Canonical activation
- Canonical local 021b07fd7a90d909ee989f3804a5a5c0eef53804 activated from 341a4bae164e212fe0998175f98969ee88ca7af9. Signed-in Guests opened and reloaded. Health and served JS parity PASS.
- 32/32 isolated tests on canonical code including SMS and WhatsApp review, copy and link checks at 1440/834/390. No eligible unique international direct profile for live handoff. No delivery claim, paid activation or production change.
- Applied only the six-file delta on 43faa94, preserving Gmail differences, file modes, index and 14 unrelated status entries. Local Gunicorn reloaded; local runtime contract passed. Roll back only this delta after checking drift. No migration.
- For actual testing select an eligible direct guest with a unique international number, review consent and use Copy / Open in Messages. No customer records edited for testing.
- Protected evidence: ops.settings.workspace/notifications/021b07fd7a-local-notifications.json SHA-256 f602ece72e7510b53760a34589b7507d3541f210c9950a59a0ce8c56d8bb8fa8.

### December 19 | ops.settings.workspace.notifications | Canonical guest handoffs
- Canonical local 021b07fd7a90d909ee989f3804a5a5c0eef53804: temporary guest tested in Codex. Both consent gates and recipient links PASS. WhatsApp web recipient PASS. SMS native launch blocked by browser policy; WhatsApp native launch unconfirmed.
- Used a unique fictional international number with no reservation. Reviewed separate custom drafts and confirmed the gate reset. No body in launch URLs. The virtual clipboard did not return the SMS draft; do not equate copy feedback with paste. No Messages or WhatsApp delivery claim.
- Copy UI reported success; clipboard paste unverified. Two prepared events, no sends. Removed fixture and two QA entries, 219 profiles before/after. No paid activation or deploy.
- Evidence: ops.settings.workspace/notifications/021b07fd7a-canonical-guest-handoffs.json SHA-256 a7c85048c3edf4bc877337e28bdc240989dfdf1ff65e197b051c552b8d88148c.

### December 19 | ops.settings.workspace.notifications | Reservation confirmation automation
- Guest portal confirmation automation 13e5b816ccd7efd68627a95c31e5828808d55504 isolated only. 41/41 Django and browser tests (1440/834/390), simulated transport; no live activation or delivery. First repeat-stay test duplicated a unique token; independent synthetic stay fixed the fixture.
- Guests > Messages: select SMS or WhatsApp, review, choose pending reservation, attest channel consent. Existing dispatch_operator_alerts checks eligibility on confirmation. One notice per stay/channel. Skipped if changed/canceled; no automatic retry on unknown. Status in thread on reload, not proof of delivery. No inbound provider integration.
- Requires migration 0037, worker and separate approved configuration (MLADIS_ALLOW_PAID_NOTICES and respective MLADIS_GUEST_SMS_ENABLED / MLADIS_GUEST_WHATSAPP_ENABLED, provider sender and approved one-variable WhatsApp template). Off. Isolated migration up/down PASS; no drift. Before any rollback pause dispatch and preserve pending rows; reversing 0037 drops them. No canonical migration.
- Evidence: ops.settings.workspace/notifications/13e5b816cc-confirmation-automation.json SHA-256 de5f10eed67f3fb1ffe3baf7b22bd5dc81b73df2bc5347fda8d2600a64b16f8d.

### Providers & Access | ops.settings.workspace.providers
- 75e281d089533bbc784d54ab035e794f0f7bf33d: show configuration only, not operational health. Report key presence, PayPal pair and SMTP backend plus host. No provider calls or secrets in responses.
- Isolated Django business profile, finance settings and notifications: 13 passed, checks clean. Not activated, browser validation pending. No live delivery or permissions changes.

### Rules & Guest Documents | ops.settings.workspace.documents
- Local activation only: 929c8aecdd5bd920b1783f332ac8d1c44f2a26f3 provider correction then f114788900946efc0b0cdb6f22808e733f7266c7. Based on 021b07fd, excludes unrelated messaging changes. Existing owner status preserved. Health 200 and port 8000 served app.js SHA256 7416dbb780b06240ed87024ca91047262a6d02798acfbc10ea8632ef85648022 matches committed build.
- Settings API and SiteSettings ModelForm, change permission, CSRF, revision compare and audit history. Publish title/version/body together; revised wording needs a new version. Reject previously accepted versions. History logs fields, not a full text archive. No schema or live terms changes.
- QA_DOCUMENTS temporary output, QA_PLAYWRIGHT module and QA_CHROME executable; manage.py test bookings.test_guest_documents bookings.test_business_profile bookings.test_booking_defaults bookings.test_finance_settings bookings.test_notification_settings. Final 18 passed, system check clean. Isolated Django Chromium 1440/834/390: providers and business readout, discard, version error, preview, publish and reload. Initial ambiguous locator exposed hidden profile truthiness; fixed and reran. Not live provider testing. No production deploy.
- Protected Settings/guest-documents/f114788900-settings.zip six synthetic screenshots, five named grants, SHA256 613d34383485077a66914e6041e040244691b51dd8f3d10ae4f1d76cdd547d4f.

### December 19 | ops.settings.workspace.notifications | Manual SMS and WhatsApp
- afd212580bf8c4b3bb7e85385b5eaa2e74f5bace active on canonical local only. Staff can preview each channel and opt into office drafts without enabling provider delivery. Save my alerts, then Refresh status to review the oldest 10 drafts. Copy text, open the office conversation and send manually. Mark sent is a staff report, not provider confirmation. Dismiss never sends. Existing drafts remain actionable after opting out. Existing automatic alert preferences are separate.
- OperatorManualChannels is an additive one-to-one preference. OperatorDelivery stores deduplicated drafts per notice, never dispatched. Templates use the policy at notice time. Only the owning staff account can resolve a draft; repeated resolution returns conflict.
- Private backup before activation SHA256 9744c553967dc2bf0cd749a49d9f25b323ed3611f3947a8ea11cf2fecaa16d9d, SQLite integrity ok at bookings.0036. Applied only 0037_operator_manual_channels; new table, no existing data rewrite. Owner changes preserved, loopback worker reloaded, health 200, Django check and migration drift clear. For code rollback reload f114788900946efc0b0cdb6f22808e733f7266c7 retaining the additive table. A future merge of the independent reservation notice migration must reconcile both migration leaves.
- npm run build:django passed (existing stay-6br warning). Local served bytes match JS 8a87e2182673ea9f06993a61cc066dc44539cc9d37bcd387436ac8a117f4ffd6, CSS 681308bc9b83551268ae723a016f7f0e9d65df770102ad7260fec0ab716c4f46. In the signed-in Codex pane, saved both manual switches, reloaded to confirm persistence, opened both previews, empty queue. No provider activation, delivery or production change.
- QA_MANUAL and QA_DOCUMENTS temporary directories, QA_PLAYWRIGHT and QA_CHROME configured. manage.py test bookings.test_manual_alert_browser bookings.test_operator_alerts bookings.test_notification_settings bookings.test_guest_documents bookings.test_business_profile bookings.test_finance_settings bookings.test_booking_defaults: 32 passed. Isolated Chromium 1440/834/390 verified switching, template/preview update, test drafts, synthetic office link targets, copy, mark, dismiss, opt-out, reload, width and page errors. Initial preview locator ambiguity corrected; separate tablet documents reload timed out once, passed on rerun.
- Protected Settings/notifications/afd212580b-manual-queue.zip: six synthetic screenshots, five named-user grants, verified SHA256 a78e1682ee3e37e1a5ea0a406709f4b13553e8f688df9e011d649cb763d664ea.

### December 19 | ops.settings.workspace | Eleven-section local verification
- Canonical local only: 5bea69a3148d0b2f4c3585ffe351d2f22e2a3126. Cumulative heads: settings/fairagent 142a34b (enforced guest question limit, usage, discard/save); settings/knowledge-base 866b327 (FAQ/source directory and editors); settings/roles-access 82e1cf9 (staff, groups, access rules); settings/integrations 5bea69a (calendar, Gmail and provider configuration, refresh and permission-scoped links). Directory edits use existing Django admin forms and permissions. Fixed false-positive provider labels, narrow-screen summary placement and selected section on reload.
- Isolated temporary file-backed SQLite and media, loopback Django + Chromium: 47 Django tests including four browser cases passed; frontend ops-layout 3/3 passed. Run bookings.test_settings_sections with QA_SETTINGS output, QA_CHROME and QA_PLAYWRIGHT alongside ops-navigation, documents, manual alert and Settings regressions. See frontend/tests/settings-sections.cjs and ops-navigation.test.cjs. At 1440/834/390: all sections, 39 distinct local destinations across widths, save/discard, permission boundaries, FAQ and source edits, group creation, filters, pagination, reload, configuration refresh and width checks. Synthetic changes only. Earlier shared-memory browser session failed on tablet; isolated file DB rerun passed without auth changes. Feed assertion corrected for seeded rows; run layout tests from frontend.
- build:django passed (existing stay-6br.jpg warning), served JS 08c657b2c8eee405560fec7e231a9a1465470a3b2b9da8c4436ab3764cdc85ce, CSS 160870bebb578682303efaa95bb17d1ca9a8620a636f0452d8d49a81f093caf0. Private pre-switch runtime backup SHA256 e1d9aa426191a4ad9cd08bc49352942d8b8d9af2f8b43915e2d74c40b70d1c10, SQLite integrity ok. No migration required, drift and Django checks clean. Preserved 14 owner status entries; reload replaced local worker, health 200. In signed-in Codex pane opened all 11 sections, refreshed Integrations and reloaded on same tab. For local rollback verify existing edits then switch code back to afd212580bf8c4b3bb7e85385b5eaa2e74f5bace and reload local Gunicorn; no database rollback.
- Protected Settings/5bea69a314-settings-sections.zip: 45 synthetic screenshots plus navigation.json, five named-user grants, verified SHA256 44e3962e5eced9fd5969342063a05e4c23f7404bda419841a26f7ca93ba846d7.
- Limits: configuration presence is not external connectivity. No real deliveries, privileges changed on real users, provider/payment changes or production deployment. SMS and WhatsApp remain manual. Model/budget switching, approvals, invitations, 2FA provisioning, key/webhook creation, Git revert and stable-release defaults are not implemented by this change. No claim of full external workflow acceptance.
