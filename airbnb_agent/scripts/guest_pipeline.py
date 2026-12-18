"""Shared, database-free Gmail -> Calendar guest projection and authenticated handoff."""
from collections import Counter
from hashlib import sha256
import json

from bookings.calendar_paid import encoded, require


def ordered(cipher, envelopes, through):
    events = []
    for key, token in envelopes.items():
        event = json.loads(cipher.decrypt(token.encode()))
        require(event["id"] == key and 0 < event["received"] <= through + 60)
        events.append(event)
    return sorted(events, key=lambda e: (e["received"], e["id"]))


def reference(row):
    return "host-" + sha256(row["confirmation_code"].encode()).hexdigest()


def project(events, matches, records):
    rows, blocked, review = {}, set(), 0
    for event in events:
        if event["kind"] == "review":
            blocked.update(event["holds"])
            review += 1
        elif event["kind"] == "reservation":
            key, row = event["key"], event["row"]
            if key != reference(row):
                raise ValueError("confirmation binding")
            prior = rows.setdefault(key, row)
            if matches.get(key) != "calendar_match" or prior != row:
                blocked.add(key)
        elif event["kind"] != "payout":
            raise ValueError("unsupported notice")
    return dict(rows=[r for k, r in rows.items() if k not in blocked],
                review=review+len(blocked.intersection(rows)), notices=records, settled=False)


def register(update, history, active, cipher):
    """Commit the whole current guest set with the mailbox checkpoint, never a lossy delta."""
    through = update["through"]
    require(through == update["payout_through"])
    matches = {k: v["match"] for k, v in update["reservations"].items()}
    known = {key: list(span) for span, key in history.rows.items()}
    for key, span in active.items():
        if known.get(key, span) != span or history.rows.get(tuple(span), key) != key:
            if key in matches:
                matches[key] = update["reservations"][key]["match"] = "review"
    events = ordered(cipher, update["envelopes"], through)
    batch = project(events, matches, update["payout_details"])
    spans = {reference(row): active[reference(row)] for row in batch["rows"]}
    receipt = update["receipt"]
    receipt["reservations"] = dict(Counter(matches.values()))
    receipt["guests"] = dict(matched=len(spans), review=batch["review"],
                             reference_links=len(known), additional=len(spans.keys()-known.keys()),
                             unmatched=len(active.keys()-known.keys()-spans.keys()),
                             unscoped_hold=any(e["kind"] == "review" and not e["holds"] for e in events))
    sealed = dict(version=1, through=through, invocation=receipt["invocation"],
                  calendar=history.upstream, spans=spans, guests=receipt["guests"], batch=batch,
                  sources=sha256(encoded(update["envelopes"])).hexdigest())
    update["guest_register"] = cipher.encrypt(encoded(sealed)).decode()


def verify(cipher, token, data, envelopes, batch, invocation):
    register = json.loads(cipher.decrypt(token.encode()))
    require(register["version"] == 1 and register["through"] == data["through"]
            and register["invocation"] == invocation and register["batch"] == batch
            and register["sources"] == sha256(encoded(envelopes)).hexdigest()
            and set(register["spans"]) == {reference(r) for r in batch["rows"]})
    return register
