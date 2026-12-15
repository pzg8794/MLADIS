# Account sign-in return

Feature: `account.authentication.login_redirect`
Classification: defect correction. Date: December 15, 2026 (America/New_York).
Starting source: `707329021c7264865d0b3534a5ce27cd3325c2b6`.
Environment: canonical-local Django at `http://127.0.0.1:8000` and the
existing `https://local.mladis.com` tunnel. Production unchanged.

## Scope

Active object: authentication. Runtime changes are limited to Django's
existing login controller configuration and default successful-login target.
Allowed files: `bookings/urls.py`, `config/settings.py`, the existing sign-in
contract tests, and this QA record. No provider credentials, callback URLs,
account provisioning, schema, booking/payment, frontend or historical source
changes. Existing owner modifications and staged files must remain untouched.
Stop condition: isolated regressions pass and actual canonical-local return
behavior is verified; no production deployment.

## Reproduction and correction

The current Codex pane had an authenticated local session. Visiting
`/accounts/login/` nevertheless rendered the sign-in form (HTTP 200). The
existing LoginView had not enabled `redirect_authenticated_user`.
Default successful login also targeted `/accounts/`, not Home.

- Enable Django LoginView's authenticated-user redirect.
- Set the shared successful-login fallback to `/` (Home).
- Retain Django/allauth handling of explicit safe return destinations.
- Preserve authentication, CSRF, provider account selection and origins.
- Do not substitute frontend-only authentication state or an arbitrary timer.

## Verification

- Regressions reproduced before the correction: authenticated login GET
  returned 200; completed Google login defaulted to `/accounts/`; a return to
  the login page could show the form after authentication.
- Existing sign-in contract script: **15 tests PASS**, Django check PASS,
  migration drift NONE; shell/launcher/proxy assertions PASS.
- Full bookings suite: **347 tests PASS**. Initial disposable-harness run had
  three missing-static-manifest errors; collecting existing static assets
  into the disposable directory corrected the harness without application
  changes. The subsequent full run passed.
- Added coverage: authenticated login GET, explicit safe account/reservation
  return, external-return rejection, password default, CSRF rejection,
  allauth Google completion, and login-page return after completion.
- Google completion uses a synthetic existing social account through the
  real allauth completion flow in Django's isolated test client. No real
  provider token exchange or new account was performed.
- Actual local browser: reloaded the previously stuck login page in the
  existing Codex tab; arrived at `/`, with Account and Sign out visible.
  `/accounts/login/?next=%2Faccounts%2F` arrived at `/accounts/` and retained
  the authenticated session. Returned the current tab to Home.
- Verified serving Gunicorn cwd and master PID before graceful worker reload;
  launcher, named tunnel, user session and historical comparison remained.
- Local runtime contract: both health URLs PASS; loopback-only bind PASS.
- No frontend source or compiled assets changed; no rebuild required.

## Limits and retention

Local controller/session return verified. A fresh Google consent/token round
trip is **NOT TESTED** in this task; it is not represented as production
acceptance. Production **NOT DEPLOYED / NOT TESTED**. Stripe remains HOLD.
No real financial action, agent request, external email or data reseeding.
No new release tag and no change to the existing formal release marker.

Remove task-owned fixture settings/static/media after recording results.
Keep the actual local website and requested historical comparison available.
Git master, existing feature ledger, matching Drive binding and Viber Issue
#3 carry the same feature ID and exact implementation revision.
