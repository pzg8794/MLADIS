# Customer booking visual evidence

Application: `32673b077a4477a1fc88e60935cdd3237831a718`.
Actual isolated Django-served Chromium; synthetic customer and regular manager,
not a mock UI or deployment. Captured December 15, 2026, during the final
458-test run. Exact image timestamps, dimensions and SHA-256 are in
`manifest.json`. Widths are CSS pixels, device scale 1 and default 100% zoom.

Synthetic price/policy text is test-only. External financial providers and real
SMTP delivery did not pass this run and are not implied by these screenshots.

## Account Creation And Return Sign-In

![Mobile signup](signup-390.jpg)
![Verified guest account after return sign-in](account-verified-390.jpg)

## Payment-Free Inquiry

![Mobile request acknowledgment](inquiry-received-390.jpg)

## Staff Reviewed Quote

![Desktop staff quote](staff-quote-1440.jpg)
![Tablet staff quote with navigation contained](staff-quote-834.jpg)
![Mobile staff quote](staff-quote-390.jpg)

## Guest Reviews Before Checkout

![Desktop guest reviewed quote](guest-quote-1440.jpg)
![Tablet guest reviewed quote](guest-quote-834.jpg)
![Mobile guest reviewed quote](guest-quote-390.jpg)

The actual browser submitted the inquiry, the manager issued the quote through
the current workspace link, and the guest opened it from their account, accepted
the checkboxes and received a controlled unavailable-provider result. No real
money or reservation inventory was consumed. See the linked feature QA record
for exact boundaries, hashes and failed-delivery disposition.
