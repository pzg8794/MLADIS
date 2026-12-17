"""Private owner view of sent notices. Never feeds a financial total."""
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal
import fcntl
import json
import re
import time

from . import payout_notices as notices
from .calendar_mirror import CalendarMirror
from .calendar_paid import PaidHistory, private_bytes, require
from .models import AirbnbGuestRecord, BookableItem, BookingCategory


class PayoutInbox:
    window = 30 * 86400
    overlap = 48 * 3600

    def __init__(self):
        self.mirror = CalendarMirror()
        self.path = self.mirror.root / "collected" / "payout-inbox.json"

    def read(self):
        if not self.path.exists() and not self.path.is_symlink():
            return {"version": 1, "records": {}, "sources": {}}
        data = json.loads(private_bytes(self.path))
        require(data["version"] == 1)
        return data

    def scan(self, source, batch=None):
        require(isinstance(source, str) and re.fullmatch("[a-f0-9]{64}", source))
        now = int(time.time())
        with (self.mirror.root / "payout-inbox.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            state = self.read()
            cursor = state["sources"].get(source, {})
            after = cursor["through"] - self.overlap if cursor else now - self.window
            if batch is None:
                return {"after": after, "through": now, "seen": cursor.get("seen", [])}
            through = batch["through"]
            require(type(through) is int and now-600 <= through <= now and through >= cursor.get("through", 0))
            seen = set(cursor.get("seen", []))
            ids = batch["ids"]
            require(isinstance(ids, list) and len(ids) <= 100 and len(set(ids)) == len(ids))
            require(all(re.fullmatch("[0-9a-f]{1,16}", key) for key in ids))
            require(set(batch["messages"]) == set(ids) - seen)
            for message in batch["messages"].values():
                ref, received, facts = message["reference"], message["received"], message["facts"]
                require(re.fullmatch("[a-f0-9]{64}", ref) and type(received) is int
                        and after-600 <= received <= now + 60 and isinstance(facts, str) and len(facts) <= 12000)
                notices.ingest(state["records"], ref, facts, received)
            state["sources"][source] = {"through": through, "seen": ids}
            require(self.path.parent.resolve() == self.path.parent and self.path.parent.stat().st_mode & 0o077 == 0)
            self.mirror._write("collected/" + self.path.name, state)
            require(self.read() == state)
            return {"checked": len(batch["messages"])}

    def report(self):
        data = self.read()
        remote = self.mirror.root / "prepared" / "payout-notices.json"
        if remote.exists() or remote.is_symlink():
            projection = json.loads(private_bytes(remote))
            data["worker_checked"] = datetime.fromtimestamp(projection["through"], timezone.utc)
            for key, row in projection["records"].items():
                if data["records"].setdefault(key, row) != row:
                    data["records"][key] = {"review": True}
        records = data["records"].values()
        ledger = PaidHistory(self.mirror.root).current()
        listings = defaultdict(list)
        for item in BookableItem.objects.filter(is_active=True, category=BookingCategory.STAY):
            listings[item.airbnb_listing_id].append(item.business_display_name)
        stays = {}
        for listing, a, b, key in AirbnbGuestRecord.objects.filter(
                check_in__isnull=False, check_out__isnull=False
        ).values_list("airbnb_listing_id", "check_in", "check_out", "source_message_id"):
            span = listing, a.isoformat(), b.isoformat()
            stays[span] = key if span not in stays else None
        paid = defaultdict(list)
        if ledger:
            for day, amount, lines in ledger["rows"]:
                paid[amount, tuple(sorted(tuple(line) for line in lines))].append(day)
        rows = []
        keys = Counter(p["key"] for r in records for p in r.get("parts", []))
        for row in records:
            if row.get("review"):
                continue
            parts = row["parts"]
            spans = tuple(sorted(tuple(p["span"]) for p in parts))
            if any(len(listings[s[0]]) != 1 for s in spans):
                continue
            hits = paid[row["usd_cents"], spans]
            if (not notices.matches(row, stays, set()) or any(keys[p["key"]] != 1 for p in parts)
                    or len(hits) > 1):
                status = "Review match"
            elif hits and abs((date.fromisoformat(hits[0]) - date.fromisoformat(row["sent"])).days) <= 3:
                status = "Paid match: " + hits[0]
            elif not ledger:
                status = "Paid unavailable"
            else:
                status = "Review date" if hits else "Sent only"
            rows.append(dict(sent=row["sent"], expected=row["expected"], status=status,
                             amount=f'{Decimal(row["usd_cents"]).scaleb(-2):,.2f} USD',
                             stays=[(listings[i][0], a, b) for i, a, b in spans]))
        checked = max((s["through"] for s in data["sources"].values()), default=None)
        return dict(rows=sorted(rows, key=lambda r: r["sent"], reverse=True),
                    checked=datetime.fromtimestamp(checked, timezone.utc) if checked else None,
                    worker_checked=data.get("worker_checked"), review=len(records)-len(rows))
