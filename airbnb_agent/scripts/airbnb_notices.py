"""Private mailbox projection only. No Django setup, DB, Paid or outgoing mail."""
from collections import Counter
from copy import deepcopy
from datetime import date, datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time

import requests

from bookings import payout_notices
from bookings.calendar_paid import encoded, private_bytes
from scripts import refresh_airbnb_guests as daily
from scripts.guest_pipeline import register
from scripts.reconcile_guest_history import GuestHistory
from scripts.refresh_guests_linux import GmailReader, PAYOUT_QUERY

OVERLAP = 48 * 3600


def read(path):
    return json.loads(private_bytes(path))


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(encoded(data))
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)
    daily.check(read(path) == data, "checkpoint")


def candidates(calendar, listings):
    """Exclude collisions even when the duplicate is not a reviewed stay."""
    rows = calendar["active"]
    keys = Counter(row["key"] for row in rows)
    spans = Counter(tuple(row["span"]) for row in rows)
    return {r["key"]: r["span"] for r in rows
            if r["status"] in {"review", "reviewed_reference", "server_link"}
            and r["span"][0] in listings and re.fullmatch("host-[0-9a-f]{64}", r["key"] or "")
            and keys[r["key"]] == spans[tuple(r["span"])] == 1}


def classify(row, key, active, held):
    if key in held or key not in active:
        return "review"
    listing, start, end = active[key]
    a, b = date.fromisoformat(start), date.fromisoformat(end)
    labels = [f"{d:%a, %b} {d.day}" for d in (a, b)]
    if (a < b and listing == row["listing_id"] and -1 <= (a-date.fromisoformat(row["received"])).days <= 365
            and labels == [row["arrival_label"], row["departure_label"]]):
        return "calendar_match"
    return "review"


def collect(readers, accounts, state, active, held, now, stays=None, *, cipher=None):
    """Commit all three mailboxes together, never exposing email or amounts in logs."""
    daily.check(state["bindings"] == {role: daily.digest(accounts[role]) for role in daily.ROLES}, "binding")
    through = state["through"]
    daily.check(now-29*86400 <= through <= now, "outage")
    payouts = dict(state["payouts"])
    details = deepcopy(state.get("payout_details", {}))
    first = "payout_details" not in state
    reservations = dict(state["reservations"])
    envelopes = dict(state.get("envelopes", {}))
    # One authenticated, minimized source object per Gmail delivery. Never retain MIME.
    if envelopes:
        daily.check(cipher is not None and all(json.loads(cipher.decrypt(token.encode()))["id"] == key
                    for key, token in envelopes.items()), "mail key")
    seen = {}
    totals = {}
    for role in daily.ROLES:
        reader, address = readers[role], accounts[role]
        seen[role] = {}
        totals[role] = {}
        for kind, query in (("guests", daily.QUERY), ("payouts", PAYOUT_QUERY)):
            after = through-OVERLAP if kind == "guests" else state["payout_through"]-OVERLAP
            if kind == "payouts" and first:
                after = now-30*86400
            daily.check(now-31*86400 <= after < now, "window")
            page = reader.search(f"{query} after:{after}", address, payouts=kind == "payouts")
            old = set(state["seen"][role][kind])
            current = set()
            for mid in page["ids"]:
                ident = daily.digest(str(int(mid, 16)) if role == "agent" else mid)
                current.add(ident)
                event = daily.digest(role + ":" + kind + ":" + ident)
                if (event in envelopes if cipher else ident in old) and not (first and kind == "payouts"):
                    continue
                if kind == "payouts":
                    notice = reader.payout_notice(mid)
                    daily.verify_sender(notice, address)
                    daily.check(after <= notice["received"] <= now+60 and notice["reference"].strip(),
                                "payout window")
                    ref = daily.digest(notice["reference"].strip())
                    supported = payout_notices.SUBJECT.match(daily.clean(notice["subject"]))
                    payouts.setdefault(ref, "unconfirmed" if supported else "review")
                    payload = {"kind": "payout", "reference": ref}
                    if supported:
                        body = reader.notice(mid, payout=True)
                        daily.check(body["reference"].strip() == notice["reference"].strip(), "payout reference")
                        transfer = {}
                        payout_notices.ingest(transfer, ref, body["text"], notice["received"])
                        key, facts = next(iter(transfer.items()))
                        payload.update(key=key, facts=facts)
                        if details.setdefault(key, facts) != facts:
                            details[key] = dict(details[key], review=True)
                else:
                    notice = reader.notice(mid)
                    daily.verify_sender(notice, address)
                    try:
                        row = daily.confirmation(notice, address, after, [])
                    except (ValueError, IndexError, KeyError):
                        # Keep changes and cancellations for review. Absence never cancels a booking.
                        reservations["notice-" + daily.digest(role + ident)] = {"review": True}
                        codes = re.findall(r"\bHM[A-Z0-9]{8}\b", notice["subject"] + " " + notice["text"])
                        payload = {"kind": "review", "holds": sorted({"host-" + daily.digest(c) for c in codes})}
                    else:
                        key = "host-" + daily.digest(row["confirmation_code"])
                        payload = {"kind": "reservation", "key": key, "row": row}
                        fields = {k: row[k] for k in ("listing_id", "arrival_label", "departure_label")}
                        fields["name_hash"] = daily.digest(row["guest_name"])
                        prior = reservations.get(key)
                        if prior and any(prior.get(k) != v for k, v in fields.items()):
                            reservations[key] = {"review": True}
                        else:
                            reservations.setdefault(key, dict(fields, received=row["received"]))
                if cipher:
                    payload.update(id=event, received=notice["received"])
                    envelopes[event] = cipher.encrypt(encoded(payload)).decode()
            seen[role][kind] = sorted(current)
            totals[role][kind] = {"hits": len(current), "new": len(current-old)}
    for key, row in reservations.items():
        row["match"] = "review" if row.get("review") else classify(row, key, active, held)
    matched = sum(payout_notices.matches(row, stays or {}, held) for row in details.values())
    return dict(state, through=now, payout_through=now, seen=seen, payouts=payouts, reservations=reservations,
                payout_details=details, envelopes=envelopes,
                receipt=dict(mailboxes=totals, reservations=dict(Counter(v["match"] for v in reservations.values())),
                             payout_details=dict(matched=matched, review=len(details)-matched),
                             payout_notices=dict(Counter(payouts.values())), paid_updated=False, crm_updated=False))


def run(jobs, secrets, session):
    folder = jobs / "notices"
    prepared = jobs / "prepared"
    with (folder / "lock").open("rb") as guard, (jobs / "calendar.lock").open("rb") as cal:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(cal, fcntl.LOCK_SH | fcntl.LOCK_NB)
        invocation = os.environ["INVOCATION_ID"]
        daily.check(re.fullmatch("[a-f0-9]{32}", invocation), "invocation")
        listings = set(os.environ["MLADIS_LISTINGS"].split(","))
        release = os.environ["MLADIS_WORKER_RELEASE"]
        current = read(prepared / "reservations.json")
        raw = private_bytes(prepared / "guest-history.json")
        daily.check(daily.digest(raw.decode()) == os.environ["MLADIS_GUEST_HISTORY_SHA256"], "history")
        now = datetime.now(timezone.utc)
        history = GuestHistory(json.loads(raw), current, release, listings, now)
        accounts = json.loads((secrets / "mailboxes").read_bytes())
        from cryptography.fernet import Fernet
        cipher = Fernet(private_bytes(folder / "pipeline.key"))
        state = read(folder / "cursor.json")
        daily.check(set(accounts) == set(daily.ROLES) and len(set(accounts.values())) == 3, "roles")
        readers = {role: GmailReader(session, role) for role in daily.ROLES}
        active = candidates(current, listings)
        update = collect(readers, accounts, state, active,
                         history.held | set(state["held"]), int(now.timestamp()), history.rows, cipher=cipher)
        daily.check(not Path("/run/mladis-maintenance").exists() and time.time()-now.timestamp() < 540, "window")
        update["receipt"].update(invocation=invocation, checked_at=now.isoformat(),
                                  calendar_invocation=history.upstream, calendar_unresolved=history.unresolved)
        register(update, history, active, cipher)
        if "publication" in state or (folder / "registry.git").exists():
            from scripts.guest_versions import publish
            publish(folder, update, save)
        save(folder / "cursor.json", update)
        receipt = dict(update["receipt"])
        if "publication" in update:
            from scripts.guest_versions import DriveBackup, replicate
            try:
                replicate(folder, save)
                receipt["registry"] = "verified"
            except Exception:
                # Mailbox state is durable. Retry only unacknowledged Git refs next run.
                receipt["registry"] = "pending"
            backup = DriveBackup(folder)
            try:
                if time.time() - now.timestamp() < 420 and not Path("/run/mladis-maintenance").exists():
                    receipt["drive"] = backup.daily(save)
                else:
                    receipt["drive"] = "deferred"
            except Exception:
                receipt["drive"] = "pending"
                receipt["drive_reason"] = backup.failure
        print(json.dumps(receipt))


if __name__ == "__main__":
    try:
        with requests.Session() as session:
            session.trust_env = False
            run(Path.home()/".mladis-jobs", Path(os.environ["CREDENTIALS_DIRECTORY"]), session)
    except Exception as exc:
        sys.exit("Airbnb notice scan incomplete: " + type(exc).__name__)
