# checkout.payment_confirmation.state

The reviewed agent candidate `085961d4d7241b1ee7fb3eb083a8c7bba9a54484`
rendered a successful authorization and confirmed reservation on its receipt
even when the inquiry had no payment record. The display also mixed estimates
and recorded transactions. The isolated regression reproduced this before the fix.

The existing payment-confirmation controller now projects the actual inquiry
state separately from the selected payment and deposit states. Its total counts
only authorized or captured transactions, not canceled, missing or pending
records. The page and text download both report the same states. The receipt
is not cached and unpaid receipts do not display confirmation share controls.

Verification scope: disposable SQLite and synthetic receipt states, mocked
payment regressions, no real charges, guest messages, or provider calls.
No template build, schema update, account update, runtime changes or release.
Canonical-local and live user verification remain `NOT_TESTED`.
