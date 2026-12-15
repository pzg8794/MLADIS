# Customer email ownership

Canonical feature: `account.authentication.trust`; scoped correction: email ownership.
The earlier draft label `account.authentication.email_ownership` is an alias of
this existing feature, not another completion track.
Classification: security defect correction; customer booking release prerequisite.
Starting revision: `9671e12fe8c7f8440cf8fb18c70268a9da3cf38e`.
Date: December 15, 2026. Production and canonical-local activation pending.

## Scope and reproduction

The owner requested verified account creation, sign-in, booking and both guest
and business receipts before a backed-up production replacement. Authentication
is the first bounded increment. Existing owner edits, OAuth origins, credentials,
CSRF enforcement, booking inventory, and production data remain unchanged.

Two isolated regressions initially failed: entering a reserved administrator
email during signup granted configured privileges; entering a past guest email
claimed their historical reservation without proving mailbox ownership. Review
also identified inquiry, payment-context, future-profile and conflicting-profile
variants of the same defect.

## Correction

- Reuse allauth email confirmation, including its existing resend/settings page.
- Reject case-insensitive duplicate email registration. Keep successful new
  signup signed in, but distinguish it from verified email ownership.
- Do not create reusable email-profile ownership or promote configured email
  privileges before confirmation.
- Centralize reservation and invoice ownership in `CustomerAccountService`.
  Email fallback requires verification and cannot override an existing owner.
- Apply the same policy to account pages, inquiry preparation and checkout
  context. Explicit inquiry ownership and authorized payment sessions remain.
- Show the backend-projected verification state in the existing account view.
  An email transport failure preserves the account and offers the existing
  email settings route; it does not claim successful delivery.

No schema changes, provider credential changes or new authentication system.

## Verification

- Original two security regressions: RED before correction.
- Focused identity regressions: **13/13 PASS** after independent source review
  corrected the future-profile and conflicting-profile variants.
- Sign-in contract script: **15/15 PASS**, Django check PASS, no migration drift,
  shell/launcher assertions PASS. Final cumulative rerun recorded at closeout.
- First widened bookings run: **393 tests, OK, 3 opt-in browser skips**. This
  preceded the final two reviewer cases; it is not the final cumulative result.
- Final cumulative bookings run: **396 tests, OK, 4 opt-in browser skips**;
  392 executed passes, zero failures. The new signup browser test was then
  explicitly enabled and passed separately for all three viewports.
- Actual Django-served Chromium: signup, application-generated confirmation
  message, confirmation POST, logout, password sign-in, account redirect,
  verified/least-privilege state and responsive form/account layout pass at
  **1440, 834 and 390 px**, device scale 1. No page JavaScript errors.
- Browser QA uses independent contexts, synthetic customers, file-backed
  disposable SQLite and a file email backend. Real SMTP delivery, Google/Meta
  token exchange, payment providers, production and canonical-local activation
  are **NOT TESTED** by this evidence.

Early browser attempts had synchronization/in-memory SQLite fixture failures;
they are retained with the successful file-backed run, not hidden or counted
as product passes. Fixture media is not canonical property-media evidence.

## Continuation and retention

Recover the accepted reviewed-quote/payment/receipt dependency set separately;
do not overwrite restored layouts or use unverified email matching again.
Stripe remains HOLD. No real charge, booking or customer communication occurred.
Production replacement is conditional on the completed customer journey and
qualified state-preserving release path, not this security increment alone.

The existing website master, feature ledger and protected Drive binding track
this ID. Keep synthetic browser results and execution logs in the established
protected evidence folder; remove task-only fixtures after durable readback.
