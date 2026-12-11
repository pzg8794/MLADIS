import json
import sys
from pathlib import Path

import django

django.setup()

from django.contrib.auth import get_user_model
from bookings.models import AgentConversation, BookingInquiry, DamageDeposit, Invoice, ReservationPaymentHold

out = Path(sys.argv[1])
trace = json.loads((out / "fixture.json").read_text())
evidence = {
    "holds": ReservationPaymentHold.objects.count(),
    "deposits": DamageDeposit.objects.count(),
    "invoices": Invoice.objects.count(),
    "inquiries": BookingInquiry.objects.count(),
    "users": get_user_model().objects.filter(username__in=["qa-desktop", "qa-tablet", "qa-mobile"]).count(),
    "cases": [],
}
for label in ["desktop", "tablet", "mobile"]:
    expected = trace.get(label, {})
    rows = list(BookingInquiry.objects.filter(email=expected.get("email", "-")))
    row = rows[0] if len(rows) == 1 else None
    conversation = AgentConversation.objects.filter(pk=expected.get("agentConversation")).first()
    evidence["cases"].append({
        "case": label,
        "one_row": bool(row),
        "id_matches": bool(row and row.pk == expected.get("id")),
        "property_matches": bool(row and row.item and row.item.slug == expected.get("slug")),
        "linked_to_signup": bool(row and row.user and row.user.email == expected.get("email")),
        "guests": row.guests if row else None,
        "status": row.status if row else None,
        "canceled_at_recorded": bool(row and row.canceled_at),
        "mail_status": row.email_delivery_status if row else None,
        "agent_mode": (conversation.metadata or {}).get("agent_mode") if conversation else None,
        "agent_guest_matches": bool(conversation and conversation.user and conversation.user.email == expected.get("email")),
    })
capture = Path(__import__("os").environ["EMAIL_FILE_PATH"])
messages = [f.read_text(errors="replace") for f in capture.iterdir() if f.is_file()] if capture.exists() else []
evidence["mail_capture"] = {
    "messages": len(messages),
    "customer_receipts": sum(any(f"To: qa-{label}@example.test" in m for label in ("desktop", "tablet", "mobile")) for m in messages),
    "operations_copies": sum("To: ops@example.test" in m for m in messages),
}
(out / "state.json").write_text(json.dumps(evidence, indent=2) + "\n")
print(json.dumps(evidence), flush=True)
