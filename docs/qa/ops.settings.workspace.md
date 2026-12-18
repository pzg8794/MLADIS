# Settings | ops.settings.workspace

## Business Profile | ops.settings.workspace.business_profile

- Application branch: settings/business-profile at de9664080a3f58362efb13865dbe4a2c765b6a25. Canonical local ce7cf78f0395acb5442ff0b838e02d5465f68d5a. Local only.
- Structure: keep one Settings family. A page has a stable ID, a short-lived settings/<page> working branch and a pinned QA reference. Integrate verified changes into the shared codebase before branching the next page. No separate copies of SiteSettings or secrets in Git.
- CHECK: June 13 Settings archive SHA-256 673db953456fba138614713f2b4af67600c5bb137179207d5e3636764ab759ac contains eight sibling panels, not a standalone Business Profile image. BusinessProfileTab at 0a3a0ca provides the original business grid, logo and side column.
- RESTORE: /ops/settings/ > Business Profile. SiteSettings via Django ModelForm, permission, CSRF, timestamp compare-and-write and transactional Django history. Only business name, contact email and public address are writable; the current logo, server language and timezone are read-only. No invented legal, phone, billing, storage or service-health data. Other panels not qualified by this pass.
- TEST: isolated Django bookings.test_business_profile, bookings.test_sidebar and bookings.tests.OpsRoutePermissionRegressionTests 14/14. Node layout and domain 35/35. After mobile tab wrapping, profile + navigation 5/5. Real synthetic submit, public API readback, discard, switching tabs, navigation persistence and fit at 1440/834/390. Invalid, stale, CSRF and staff without permission rejected. No live profile changes. Change history link rendered; destination not browser-tested.
- LOCAL: Django check + health OK. Signed-in Codex tab renders controls. JS SHA-256 14e94789b74486a1ad343f2e340a6ce1c6c298b722dc609167d1847145802534; CSS 52ffc7b40c90572127713070b893a85081610766815c4059cff66b5aff34e41f. Existing owner changes preserved. No migration, production deployment or provider changes.
- Evidence key: ops.settings.workspace/business-profile/de9664080a.zip (synthetic screenshots + result.json); SHA-256 78a4a28d6ef7956437cd293f47301e0bb823dfd82b320e1d633acf9b7a615930.
