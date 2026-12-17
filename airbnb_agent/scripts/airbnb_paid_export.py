"""Validate a private Airbnb Paid export before the existing calendar import.

The control and reviewed history digest are independent of the CSV. Linux
also publishes an amount-free private projection. Only canonical local
can advance the owner's ledger and Drive.
"""
import csv
from datetime import datetime
from decimal import Decimal
import fcntl
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from django.conf import settings
from django.utils import timezone

from bookings.calendar_paid import PaidHistory, encoded, private_bytes, require


FIELDS = ["Date", "Type", "Start date", "End date", "Listing", "Currency", "Amount", "Paid out"]
DETAIL = {"Reservation", "Adjustment", "Resolution Adjustment", "Resolution Payout",
          "Cancellation Fee", "Cancellation Fee Refund"}


def cents(value):
    require(re.fullmatch(r"-?[0-9]{1,12}\.[0-9]{2}", value))
    return int(Decimal(value) * 100)


def iso(value):
    return datetime.strptime(value, "%m/%d/%Y").date().isoformat()


def history_hash(rows):
    # Airbnb can reorder historical transfers and detail lines. Retain multiplicity.
    return sha256(encoded(sorted([s, n, sorted(lines)] for s, n, lines in rows))).hexdigest()


def checkpoint(ledger):
    """Send fingerprints, not a second copy of owner history, to the worker."""
    recovered = ledger.get("reviewed_spans", {})
    PaidHistory.sanitized(ledger)
    rows = ledger["rows"]
    require(len(rows) >= 3 and sum(r[1] for r in rows) == ledger["usd_cents"])
    complete = []
    for row in rows:
        sent, amount, lines = row
        extra = recovered.get(sha256(encoded(row)).hexdigest(), [])
        complete.append([sent, amount, lines + extra])
    return dict(count=len(rows), history=history_hash(complete), as_of=ledger["as_of"],
                anchors=sha256(encoded(rows[:3])).hexdigest(), listings=sorted(ledger["listings"]))


def transfers(raw, mapping):
    records = csv.reader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    require(next(records, None) == FIELDS)
    rows = []
    balance = 0
    for record in records:
        sent, kind, start, end, title, currency, amount, paid = record
        sent = iso(sent)
        require(currency == "USD")
        if kind == "Payout":
            require(not any((start, end, title, amount)) and balance == 0)
            require(not rows or rows[-1][0] >= sent)
            balance = cents(paid)
            require(balance > 0)
            rows.append([sent, balance, []])
        else:
            require(kind in DETAIL and rows and sent == rows[-1][0] and not paid and title in mapping)
            balance -= cents(amount)
            rows[-1][2].append([mapping[title], iso(start), iso(end)])
    require(balance == 0)
    return rows


def checked_rows(raw, day, base, mapping):
    """Check shape, balance and continuity before holding a report. Not a Paid decision."""
    require(sorted(mapping.values()) == sorted([*base["listings"], "other"]))
    rows = transfers(raw, mapping)
    full = dict(as_of=day, usd_cents=sum(row[1] for row in rows), rows=rows)
    PaidHistory.validate(full, base["listings"])
    added = len(rows) - base["count"]
    require(added >= 0 and base["count"] >= 3 and full["as_of"] >= base["as_of"])
    require(history_hash(rows[added:]) == base["history"])
    require(sha256(encoded(rows[added:added+3])).hexdigest() == base["anchors"])
    require(len(set(map(encoded, rows))) == len(rows))
    return rows


def validate(raw, control, base, mapping):
    require(set(control) == {"as_of", "usd_cents", "csv_sha256"})
    require(control["csv_sha256"] == sha256(raw).hexdigest())
    rows = checked_rows(raw, control["as_of"], base, mapping)
    total = control["usd_cents"]
    require(type(total) is int and sum(row[1] for row in rows) == total)
    return dict(as_of=control["as_of"], usd_cents=total, rows=rows[:len(rows)-base["count"]+3])


def projection(out, base):
    digest = base["projection_sha256"]
    require(re.fullmatch("[0-9a-f]{64}", digest))
    data = private_bytes(out / f"airbnb-paid-{digest}.json")
    require(sha256(data).hexdigest() == digest)
    prior = json.loads(data)
    require(prior["object"] == "ops.calendar" and prior["source"] == "airbnb.paid"
            and prior["schema_version"] == 1 and prior["as_of"] == base["as_of"]
            and prior["payout_rows"] == base["count"])
    return prior


def next_projection(out, base, day, rows):
    # CSV includes the reviewed supplemental spans. Carry only reviewed
    # classifications from the previous projection, never infer occupancy.
    prior = projection(out, base)
    flags = [[r["listing_id"], r["check_in"], r["check_out"]] for r in prior["stays"] if r["canceled"]]
    ledger = dict(canceled=flags, pending_review=base["pending_review"], listings=base["listings"])
    require(PaidHistory.sanitized(dict(ledger, as_of=base["as_of"], rows=rows[-base["count"]:])) == prior)
    ledger.update(as_of=day, rows=rows, usd_cents=sum(r[1] for r in rows))
    data = encoded(PaidHistory.sanitized(ledger))
    following = dict(checkpoint(ledger), projection_sha256=sha256(data).hexdigest(),
                     pending_review=ledger["pending_review"])
    return following, data


def run(root, invocation):
    require(re.fullmatch("[a-f0-9]{32}", invocation))
    inbox = root / "incoming"
    out = root / "prepared"
    day = timezone.localdate().isoformat()
    marker = inbox / "ready.json"
    with (root / "lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = private_bytes(marker)
        control = json.loads(manifest)
        require(control["as_of"] == day)
        source = inbox / (day + ".csv")
        require(source.is_file() and source.stat().st_size <= 8_000_000)
        raw = private_bytes(source)
        pointer = inbox / "checkpoint.json"
        original = private_bytes(pointer)
        base = json.loads(original)
        mapping = json.loads(private_bytes(inbox / "listings.json"))
        if base.get("last_csv") == control["csv_sha256"] and base["as_of"] == day:
            # Power loss after advancing the private head but before removing ready.json.
            projection(out, base)
            prior = json.loads(private_bytes(out / f"verified-{day}.json"))
            require(prior["csv_sha256"] == base["last_csv"] and prior["rows"] == base["count"])
            require(prior["projection_sha256"] == base["projection_sha256"])
            require(prior["control_sha256"] == sha256(manifest).hexdigest())
            require(prior["input_sha256"] == sha256(private_bytes(out / f"paid-{day}.json")).hexdigest())
            validate(raw, control, base, mapping)
            require(private_bytes(marker) == manifest)
            marker.unlink()
            return
        batch = validate(raw, control, base, mapping)
        payload = encoded(batch)
        require(len(payload) <= 256_000)
        receipt = dict(invocation=invocation, checked_at=timezone.now().isoformat(),
                       csv_sha256=control["csv_sha256"], checkpoint=base["history"],
                       input_sha256=sha256(payload).hexdigest(), added=len(batch["rows"])-3,
                       rows=base["count"]+len(batch["rows"])-3, published=False)
        require(not Path("/run/mladis-maintenance").exists() and private_bytes(marker) == manifest)
        artifacts = [(f"paid-{day}.json", payload)]
        following = None
        if "projection_sha256" in base:
            following, data = next_projection(out, base, day, transfers(raw, mapping))
            following["last_csv"] = control["csv_sha256"]
            digest = following["projection_sha256"]
            receipt.update(projection_sha256=digest, control_sha256=sha256(manifest).hexdigest())
            artifacts.append((f"airbnb-paid-{digest}.json", data))
        artifacts.append((f"verified-{day}.json", encoded(receipt)))
        for name, content in artifacts:
            target = out / name
            if target.exists() or target.is_symlink():
                existing = private_bytes(target)
                if not name.startswith("verified-"):
                    require(existing == content)
                else:
                    previous = json.loads(existing)
                    require(all(previous[k] == value for k, value in receipt.items()
                                if k not in {"invocation", "checked_at"}))
                continue
            # Same-directory link publishes only a complete file and never overwrites a different run.
            with tempfile.NamedTemporaryFile(dir=out) as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
                os.link(stream.name, target)
            require(private_bytes(target) == content)
        require(private_bytes(marker) == manifest and private_bytes(pointer) == original)
        if following:
            require(not Path("/run/mladis-maintenance").exists())
            with tempfile.NamedTemporaryFile(dir=inbox, delete=False) as stream:
                temp = Path(stream.name)
                try:
                    stream.write(encoded(following))
                    stream.flush()
                    os.fsync(stream.fileno())
                    os.replace(temp, pointer)
                finally:
                    temp.unlink(missing_ok=True)
            require(private_bytes(pointer) == encoded(following))
            projection(out, following)
        marker.unlink()


if __name__ == "__main__":
    settings.configure(USE_TZ=True, TIME_ZONE="America/New_York")
    try:
        run(Path.home()/".mladis-jobs"/"paid-export", os.environ["INVOCATION_ID"])
    except Exception as error:
        sys.exit("Paid export held: " + type(error).__name__)
