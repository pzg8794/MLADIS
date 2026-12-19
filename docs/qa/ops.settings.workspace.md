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
