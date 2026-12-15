# Reservation entry - owner visual review

Feature: `ops.reservations.workspace` / booking entry.

Status: DESIGN REVIEW ONLY. No application implementation or activation.
Baseline: `64511072e863ba6b61911bf956c282be970647a3`.
Reviewed December 15, 2026, America/New_York.

## Scope and source recovery

The existing New reservation action routes to the operational Django admin at
`/admin/bookings/bookinginquiry/add/`. It is not the modern MLADIS entry form.
Its raw model fields include payment amounts, attribution and audit flags that
should not be independently editable in an ordinary booking-entry workflow.
The current normal application remains unchanged.

Checked the Downloads recovery index and verified the existing private recovery
archive checksum before extracting the named design export. That export contains
branding, not a reservation-entry form. The index also lists settings and shipping
designs; no dedicated reservation-entry file was identified. The repository's
`CalendarSelectionModal` was recovered, but it creates availability holds and is
not a guest reservation form. No claim is made that this proposal is an older
approved form. It follows the existing MLADIS console visual vocabulary.

References:

- [Reservations object contract](../../architecture/reservations/README.md)
- [MVC contract](../../engineering/oop-mvc-contract.md)
- [Shared console shell](../../../frontend/src/ui/components/DashboardLayout.tsx)
- [Existing booking form](../../../airbnb_agent/bookings/forms.py)
- [Existing Reservations QA](../../qa/ops.reservations.workspace.md)

## Review

Open [index.html](index.html) locally, or run the narrowly scoped static preview:

```sh
airbnb_agent/.venv/bin/python docs/design/reservation-create/preview.py
```

The helper prints its ephemeral loopback URL. It serves only the five review
files and existing public MLADIS logo. It does not import Django, load environment
credentials, access SQLite, accept POSTs, expose the repository directory, or
contact external services. Its CSP denies network API calls and form navigation.

The amber banner and synthetic `example.test` address identify design evidence.
Create request only opens an explicitly labeled preview dialog. Check dates is
disabled: no availability, price, booking or payment verification is simulated.
The summary responds to dates, product and guest count solely to demonstrate
layout. The property values are examples, not a new settings source of truth.
No local storage, cookies, message delivery, provider calls or data writes occur.

## Intended bounded implementation after owner visual acceptance

1. Specialize `BookingInquiryForm` for staff entry rather than duplicate its
   validation or introduce a second reservation model. Clear operator name/email
   defaults: the operator is not the guest.
2. Coordinate creation in an existing-architecture service using `BookingInquiry`,
   `CustomerProfile`, pricing and availability services. Do not call the public
   request service unchanged: it assigns the signed-in requester as guest and
   attaches marketing attribution. Staff identity belongs to audit provenance,
   not the guest account or a campaign.
3. Protect entry with existing staff/model permissions and CSRF. Allowlist form
   fields. Never accept financial totals, quote acceptance, confirmation,
   delivery status, analytics or audit flags supplied through hidden POST fields.
4. Create a NEW request, not a confirmed reservation. Recheck availability on
   submit. Existing confirmation service remains authoritative for inventory
   ownership, including combined-unit collisions. No charge, hold or outbound
   notification occurs merely by adding a request.
5. Render this projection inside the shared console. Display server-backed field
   errors without losing values, server-provided properties/capacities and a
   truthful request/quote state. Reuse the form foundation for later edit work
   only if its different lifecycle rules are explicitly covered.

This is a proposal, not a claim that the backend has already changed. It does
not authorize broader pricing, quote, payment, calendar or authentication work.

## Actual design verification

- Browser: existing Codex right-hand pane; no Chrome/profile changes.
- Desktop: 1440 CSS px, no horizontal overflow; form and summary alongside.
- Tablet: 834 CSS px, no horizontal overflow; full form and summary usable.
- Mobile: approximately 390 CSS px (389 measured because of retained 67% browser
  zoom), no horizontal overflow; fields and summary stack.
- Existing logo rendered; no broken image or console error/warning.
- Invalid G-101 guest count 8 produces inline error and focused summary while
  retaining guest, dates and product entries.
- Changing to combined and 14 guests updates the summary. Valid submission opens
  only the preview dialog, explicitly stating no record/communication occurred.
- Existing browser zoom preserved; temporary viewport overrides reset.
- Screenshots were shown in the Codex conversation; these are mock/design
  evidence, not application or deployment evidence.

Next gate: Piter's visual acceptance, then scoped local implementation and
synthetic end-to-end verification. No deployment authorization is claimed.

## Reproducibility and cleanup

`icons.js` is generated from the repository's installed Lucide library:

```sh
node docs/design/reservation-create/build-icons.cjs
```

No dependencies were installed. Source recovery downloads are task-cache-only;
the canonical restricted archive and source images remain unchanged. Keep this
small review artifact, not duplicate Downloads trees. Any preview helper retained
for active owner review must be stopped when that review is finished.
