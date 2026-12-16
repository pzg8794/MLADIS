"""Read-only comparison of legacy guest rows, reviewed history and the private Calendar job."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile


def check(valid):
    if not valid:
        raise ValueError("Guest source mismatch")


def span(values, listings):
    listing, start, end = values
    check(listing in listings and date.fromisoformat(start) < date.fromisoformat(end))
    return listing, start, end


class GuestHistory:
    """Never infer a person's identity or a confirmed reservation from a date match."""

    def __init__(self, reference, current, release, listings, now):
        receipt = current["receipt"]
        checked = datetime.fromisoformat(receipt["checked_at"])
        check(now - timedelta(hours=2) <= checked <= now and receipt["release"] == release
              and receipt["feeds"] == len(listings) and re.fullmatch("[0-9a-f]{32}", receipt["invocation"]))
        self.cutoff = reference["as_of"]
        check(date.fromisoformat(self.cutoff) <= now.date())
        self.rows = {}
        for key, values in reference["paid"].items():
            check(re.fullmatch("host-[0-9a-f]{64}", key) and values[2] <= self.cutoff)
            self.rows[span(values, listings)] = key
        check(len(self.rows) == len(reference["paid"]) > 0)
        self.paid = len(self.rows)
        self.held = set(reference["held"])
        check(self.held.issubset(self.rows.values()))
        self.payouts = reference["payout_rows"]
        self.upstream = receipt["invocation"]
        self.unresolved = receipt["pending"] + receipt["absent"]
        check(receipt["reserved"] == len(current["active"]) and receipt["absent"] == len(current["missing"]))
        for row in current["active"]:
            if row["status"] in ("reviewed_reference", "server_link"):
                key = row["key"]
                stay = span(row["span"], listings)
                check(re.fullmatch("host-[0-9a-f]{64}", key) and key not in self.rows.values() and stay not in self.rows)
                self.rows[stay] = key
        check(len(self.rows) - self.paid == receipt["matched"] == receipt["reserved"] - receipt["pending"])

    def compare(self, rows):
        results = {}
        counts = Counter()
        for pk, source, listing, start, end, linked in rows:
            stay = (listing, start, end)
            match = self.rows.get(stay)
            if match in self.held or source in self.held:
                state = "mail_hold"
            elif source and source.startswith("host-"):
                state = "verified_link" if match == source and linked else "review_link"
            elif match:
                state = "same_span_only"
            elif start and end and any(l == listing and a < end and start < b for l, a, b in self.rows):
                state = "overlap_only"
            else:
                state = "unmatched"
            results[str(pk)] = state
            counts[state] += 1
        return dict(counts=dict(counts), rows=results, paid_as_of=self.cutoff,
                    payout_rows=self.payouts, paid_stays=self.paid, mail_holds=len(self.held),
                    reviewed_reserved=len(self.rows)-self.paid,
                    calendar_unresolved=self.unresolved, calendar_invocation=self.upstream)


def run(jobs, app):
    from bookings.calendar_paid import private_bytes
    from bookings.models import AirbnbGuestRecord
    from django.db import connection

    release = os.environ["MLADIS_WORKER_RELEASE"]
    invocation = os.environ["INVOCATION_ID"]
    check(re.fullmatch("[a-f0-9]{40}", release) and re.fullmatch("[0-9a-f]{32}", invocation))
    check(json.loads((app / ".mladis-release-identity.json").read_bytes())["commit_sha"] == release
          and not (app / ".mladis-code-only/pending.json").exists())
    db = app / "db.sqlite3"
    check(db.resolve() == db and db.is_file() and connection.vendor == "sqlite"
          and Path(connection.settings_dict["NAME"]) == db)
    root = jobs / "prepared"
    raw = private_bytes(root / "guest-history.json")
    digest = hashlib.sha256(raw).hexdigest()
    check(digest == os.environ["MLADIS_GUEST_HISTORY_SHA256"])
    now = datetime.now(timezone.utc)
    history = GuestHistory(json.loads(raw), json.loads(private_bytes(root / "reservations.json")),
                           release, set(os.environ["MLADIS_LISTINGS"].split(",")), now)
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA query_only=ON")
        cursor.execute("PRAGMA query_only")
        check(cursor.fetchone() == (1,))
    result = history.compare((pk, source, listing, str(a) if a else None, str(b) if b else None, profile)
                             for pk, source, listing, a, b, profile in AirbnbGuestRecord.objects.values_list(
                                 "pk", "source_message_id", "airbnb_listing_id", "check_in", "check_out",
                                 "customer_profile_id"))
    result.update(checked_at=now.isoformat(), invocation=invocation, release=release, reference_sha256=digest,
                  mode="comparison_only", gmail_refreshed=False, paid_refreshed=False)
    target = root / "guest-comparison.json"
    with tempfile.NamedTemporaryFile(dir=root, delete=False, mode="w") as out:
        try:
            json.dump(result, out, sort_keys=True)
            out.flush()
            os.fsync(out.fileno())
            os.replace(out.name, target)
        finally:
            Path(out.name).unlink(missing_ok=True)
    check(json.loads(private_bytes(target)) == result)
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}))


def main():
    app = Path.cwd()
    jobs = Path(__file__).resolve().parent
    with (app / ".mladis-code-only/lock").open("rb") as release, (jobs / "calendar.lock").open("rb") as calendar:
        for lock in (release, calendar):
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        sys.path[:0] = [str(app), str(jobs / "lib")]
        os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
        import django
        django.setup()
        import bookings
        bookings.__path__.insert(0, str(jobs / "bookings"))
        run(jobs, app)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit("Guest comparison incomplete: " + type(error).__name__)
