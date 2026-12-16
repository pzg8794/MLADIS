"""Local Guests heartbeat. Read-only calendar and mail; commit only a private cursor."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from email import policy
from email.parser import BytesParser
import fcntl
import hashlib
import imaplib
import json
import os
from pathlib import Path
import re
import ssl
import sys
import time

from django.conf import settings
from django.db import connection, transaction
from django.utils.timezone import localdate, now


QUERY = ('from:airbnb.com {subject:"reservation confirmed" subject:"reserva confirmada" '
         'subject:"reservación confirmada" subject:"reservacion confirmada" '
         'subject:cancelled subject:canceled subject:cancelada subject:cancellation '
         'subject:cancelación subject:cancelacion subject:alteration subject:"reservation change" '
         'subject:"reservation updated" subject:"cambio de reservación" '
         'subject:"modificación de la reserva" subject:"reserva modificada" subject:"reservación modificada"}')
ROLES = ("personal", "workspace", "agent")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def clean(text):
    return " ".join(re.sub(r"[\u200b\u200e\u200f\u2066-\u2069]", "", text).split())


def labels(body):
    # Translate date labels, not years: the existing importer must find one real stay.
    section = re.split(r"check.in\s+check.out", clean(body), flags=re.I)[1][:70]
    dates = re.findall(r"(\w{3}),\s*(?:(\d{1,2})\s+(\w{3})|(\w{3})\s+(\d{1,2}))\b", section.lower())
    check(len(dates) == 2, "dates")
    days = dict(zip("dom lun mar mié jue vie sáb".split(), "Sun Mon Tue Wed Thu Fri Sat".split()))
    months = dict(zip("ene feb mar abr may jun jul ago sep oct nov dic".split(),
                      "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()))
    return [f"{days.get(d, d.title())}, {months[m] if m else en.title()} {int(n or day)}"
            for d, n, m, en, day in dates]


def confirmation(notice, address, after, held):
    auth = notice["authentication"]
    check(re.search(r"@(?:[\w-]+\.)*airbnb\.com>?\s*$", notice["sender"], re.I)
          and re.match(r"^\s*mx\.google\.com;[\s\S]*?\bdmarc=pass\b[^;]*?\bheader\.from=(?:[\w-]+\.)*airbnb\.com(?=[\s;]|$)", auth, re.I)
          and notice["delivered"].lower() == address, "sender or recipient")
    subject = clean(notice["subject"])
    match = re.match(r"^(?:reservation confirmed|reserva(?:ci[oó]n)? confirmada)\s*[-:–]\s*(.+?)\s+(?:arrives|llega)\b", subject, re.I)
    check(match, "amendment, cancellation or unsupported notice")
    body = clean(notice["text"])
    codes = set(re.findall(r"\bHM[A-Z0-9]{8}\b", body))
    listings = set(re.findall(r"airbnb\.com/rooms/(\d+)", body))
    check(len(codes) == len(listings) == 1 and not codes.intersection(held), "ambiguous or held")
    arrival, departure = labels(body)
    stamp = int(notice["received"])
    check(after <= stamp <= int(time.time()) + 60, "mail window")
    return dict(guest_name=match[1], confirmation_code=codes.pop(), listing_id=listings.pop(),
                arrival_label=arrival, departure_label=departure,
                received=datetime.fromtimestamp(stamp, timezone.utc).date().isoformat())


def agent_mail(address, after, seen):
    # No OAuth grant or stored connector token. Never mark mail as read.
    check(address and settings.EMAIL_HOST == "smtp.gmail.com"
          and address == os.getenv("MLADIS_AGENT_ADMIN_EMAIL", "").lower(), "agent binding")
    with imaplib.IMAP4_SSL("imap.gmail.com", ssl_context=ssl.create_default_context(), timeout=18) as mail:
        mail.login(settings.EMAIL_HOST_USER, settings.EMAIL_HOST_PASSWORD)
        folders = [line.split(b' "/" ')[-1].decode() for line in mail.list()[1] if b"\\All " in line]
        check(len(folders) == 1 and mail.select(folders[0], readonly=True)[0] == "OK", "agent inbox")
        # IMAP quoted search requires ASCII. Include the Spanish notice variants.
        q = QUERY.replace("ó", "o").replace("í", "i").replace('"', '\\"')
        ok, hits = mail.uid("search", None, "X-GM-RAW", f'"{q} after:{after}"')
        check(ok == "OK" and len(hits[0].split()) <= 100, "agent search")
        result = {}
        for uid in hits[0].split():
            ok, meta = mail.uid("fetch", uid, "(X-GM-MSGID)")
            check(ok == "OK", "agent id")
            key = digest(re.search(rb"X-GM-MSGID (\d+)", meta[0])[1].decode())
            result[key] = None
            if key in seen:
                continue
            ok, parts = mail.uid("fetch", uid, "(BODY.PEEK[] INTERNALDATE)")
            check(ok == "OK", "agent notice")
            header, raw = parts[0]
            msg = BytesParser(policy=policy.default).parsebytes(raw)
            result[key] = dict(sender=str(msg["From"]), delivered=str(msg["Delivered-To"]),
                               authentication=str(msg["Authentication-Results"]), subject=str(msg["Subject"]),
                               received=time.mktime(imaplib.Internaldate2tuple(header)),
                               text=msg.get_body(preferencelist=("plain",)).get_content())
        return result


def calendar(private_feed_ids=()):
    from bookings.guest_intake import ReviewedGuestImport
    from bookings.models import AirbnbGuestRecord, CalendarFeed
    from bookings.calendar_mirror import CalendarAnalytics, CalendarMirror
    from bookings.management.commands.refresh_calendar_paid import Command as Paid

    mirror = CalendarMirror()
    with (mirror.root / "paid.lock").open("rb") as lock, transaction.atomic():
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        receipt = json.loads((mirror.root / "paid-refresh.json").read_bytes())
        cutoff, sha, _ = CalendarAnalytics.history()
        check(not mirror.pending.exists() and receipt["status"] in ("updated", "unchanged")
              and localdate(datetime.fromisoformat(receipt["checked_at"])) == localdate()
              and receipt["as_of"] == cutoff == localdate().isoformat()
              and receipt["source_sha256"] == sha and Paid.projection_hash(mirror, sha), "Paid or mirror stale")
        listings, spans, as_of = ReviewedGuestImport.calendar_matches(private_feed_ids=private_feed_ids)
        check(as_of == cutoff and listings and "" not in listings and all(len(v) == 1 for v in listings.values()),
              "Calendar listing")
        feeds = CalendarFeed.objects.filter(is_active=True, last_checked_at__gte=now() - timedelta(hours=2),
                                            last_checked_at__lte=now())
        feeds = (feeds.filter(item_id__in=private_feed_ids) if private_feed_ids
                 else feeds.exclude(airbnb_ical_url=""))
        check({v[0].pk for v in listings.values()} == set(feeds.values_list("item_id", flat=True)), "feed stale")
        rows = AirbnbGuestRecord.objects.filter(source_message_id__startswith="host-", customer_profile__isnull=False)
        counts = Counter((pk, a.isoformat(), b.isoformat()) for pk, a, b in rows.values_list("item_id", "check_in", "check_out"))
        return dict(feeds=len(listings), payouts=receipt["rows"], paid=list(spans.values()).count("paid"),
                    ical=list(spans.values()).count("ical"), linked=len(counts.keys() & spans.keys()),
                    gaps=len(spans.keys() - counts.keys()), historical=len(counts.keys() - spans.keys()),
                    duplicates=sum(n > 1 for n in counts.values()))


def review_notices(rows, held_names, private_feed_ids=()):
    from bookings.guest_intake import ReviewedGuestImport
    from bookings.models import AirbnbGuestRecord

    if not rows:
        return {}
    importer = ReviewedGuestImport()
    report = importer.preview(json.dumps(rows), private_feed_ids=private_feed_ids)["rows"]
    outcomes = Counter()
    for row, item in zip(rows, report, strict=True):
        status = item["result"]
        if status == "Existing record differs":
            # The host roster may show a first name only. Verify the reservation
            # independently; never merge, rename, or silently dismiss the discrepancy.
            key = "host-" + digest(row["confirmation_code"])
            start, end = item["dates"].split(" to ")
            matches = AirbnbGuestRecord.objects.filter(
                source_message_id=key, item__airbnb_listing_id=row["listing_id"],
                airbnb_listing_id=row["listing_id"], customer_profile__isnull=False,
                check_in=start, check_out=end)
            if matches.count() == 1:
                held_names.add(key)
                status = "Linked; name held"
        outcomes[status] += 1
    return dict(outcomes)


def run(mode, batch, initialize=False, *, agent_reader=None, private_feed_ids=()):
    from bookings.calendar_paid import private_bytes
    from bookings.guest_gmail import GuestMailbox

    box = GuestMailbox()
    cursor = box.folder / "daily-private.json"
    with (box.folder / "gmail.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        private = private_bytes(box.file)
        base = json.loads(private)
        progress = json.loads(private_bytes(box.folder / "gmail-progress.json"))
        check(progress["sha256"] == hashlib.sha256(private).hexdigest() and base["through"] > 0
              and not base["pending"] and "started" not in base, "personal checkpoint")
        owners = {a.lower() for a in settings.MLADIS_WORKBOARD_OWNER_EMAILS}
        personal, = (a for a in owners if digest(a) == base["mailbox"])
        workspace, = owners - {personal}
        addresses = dict(personal=personal, workspace=workspace, agent=settings.EMAIL_HOST_USER.lower())
        bindings = {role: digest(addr) for role, addr in addresses.items()}
        check(len(set(bindings.values())) == 3, "distinct accounts")
        clock = int(time.time())
        start = clock if mode == "plan" else batch["start"]
        check(clock - 900 <= start <= clock, "expired plan")
        if initialize:
            check(not cursor.exists() and not cursor.is_symlink(), "already initialized")
            saved = dict(through=0, seen={r: [] for r in ROLES}, bindings=bindings, held_names=[])
        else:
            saved = json.loads(private_bytes(cursor))
            check(saved["bindings"] == bindings and 0 < saved["through"] < start, "cursor or accounts")
        after = {r: saved["through"] - box.overlap if saved["through"] else start - 30 * 86400 for r in ROLES}
        if initialize:
            after["personal"] = base["through"] - box.overlap
        check(min(after.values()) >= start - 31 * 86400, "long outage: review bounded catch-up")
        version = digest(json.dumps([saved, progress["sha256"]], sort_keys=True))
        if mode == "plan":
            return dict(start=start, version=version, queries={r: f"{QUERY} after:{after[r]}" for r in ROLES[:2]})

        check(batch["version"] == version, "checkpoint changed")
        seen = {r: set(saved["seen"][r]) for r in ROLES}
        seen["personal"].update(map(digest, base["seen"]))
        fresh, messages = {}, {}
        for role in ROLES[:2]:
            source = batch[role]
            ids = source["ids"]
            check(source["email"].lower() == addresses[role] and source["complete"] is True
                  and source["query"] == f"{QUERY} after:{after[role]}"
                  and isinstance(ids, list) and len(ids) == len(set(ids)) <= 100
                  and all(re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", i) for i in ids), "incomplete search")
            fresh[role] = [i for i, key in enumerate(ids) if digest(key) not in seen[role]]
            messages[role] = {digest(key): source.get("notices", {}).get(key) for key in ids}
        if mode == "select":
            return fresh
        messages["agent"] = (agent_reader or agent_mail)(addresses["agent"], after["agent"], seen["agent"])
        coverage = calendar(private_feed_ids)
        result = dict(coverage)
        rows = []
        for role in ROLES:
            keys = messages[role].keys() - seen[role]
            result[role] = dict(hits=len(messages[role]), new=len(keys))
            for key in sorted(keys):
                rows.append(confirmation(messages[role][key], addresses[role], after[role], base["held"]))
        held_names = set(saved["held_names"])
        outcomes = review_notices(rows, held_names, private_feed_ids)
        result["name_reviews"] = len(held_names)
        result["outcomes"] = outcomes
        result["advanced"] = False
        if result["gaps"] or result["duplicates"] or outcomes.keys() - {"Already loaded", "Duplicate", "Linked; name held"}:
            return result
        check(calendar(private_feed_ids) == coverage, "calendar changed")
        result["advanced"] = True
        box._save(cursor, dict(through=start, bindings=bindings, seen={r: sorted(messages[r]) for r in ROLES},
                               held_names=sorted(held_names), receipt=result))
        return result


if __name__ == "__main__":
    import django

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "select", "record"))
    parser.add_argument("--initialize", action="store_true", help="First bounded Workspace check only")
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd()))
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    django.setup()
    try:
        db = Path.cwd() / "db.sqlite3"
        check(connection.vendor == "sqlite" and db.is_file() and db == db.resolve()
              and Path(connection.settings_dict["NAME"]) == db, "local only")
        with connection.cursor() as c:
            c.execute("PRAGMA query_only=ON")
        output = run(args.mode, {} if args.mode == "plan" else json.load(sys.stdin), args.initialize)
        print(json.dumps(output))
        if output.get("advanced") is False:
            sys.exit(2)
    except Exception as exc:
        # Mail parsing and IMAP failures can contain private source fragments.
        sys.exit("Guests refresh blocked; inspect source and checkpoint. " + type(exc).__name__)
