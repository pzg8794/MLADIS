"""Owner-local Airbnb Paid ledger. No reservation mutations, identity or bank fields."""
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re

from django.utils import timezone


def require(ok):
    if not ok:
        raise ValueError("Paid history failed validation; keep prior version.")


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def private_bytes(path):
    for item in (path.parent.parent, path.parent, path):
        require(item.resolve() == item and item.stat().st_uid == os.getuid()
                and not item.stat().st_mode & 0o077)
    return path.read_bytes()


class PaidHistory:
    """Anchor each newest-first prefix to three prior payouts and the all-dates USD control."""

    def __init__(self, root):
        self.folder = Path(root).expanduser() / "collected"
        self.pointer = self.folder / "paid-head.json"

    def current(self):
        if not self.pointer.exists() and not self.pointer.is_symlink():
            return None
        sha = json.loads(private_bytes(self.pointer))
        require(re.fullmatch("[0-9a-f]{64}", sha))
        raw = private_bytes(self.folder / f"ledger-{sha}.json")
        require(hashlib.sha256(raw).hexdigest() == sha)
        return json.loads(raw)

    @staticmethod
    def validate(batch, listings):
        require(set(batch) == {"as_of", "usd_cents", "rows"})
        require(date.fromisoformat(batch["as_of"]).isoformat() == batch["as_of"] == timezone.localdate().isoformat())
        require(type(batch["usd_cents"]) is int and isinstance(batch["rows"], list) and len(batch["rows"]) >= 3)
        for row in batch["rows"]:
            require(isinstance(row, list) and len(row) == 3)
            sent, cents, lines = row
            require(date.fromisoformat(sent).isoformat() == sent <= batch["as_of"])
            require(type(cents) is int and cents > 0 and isinstance(lines, list) and lines)
            for line in lines:
                require(isinstance(line, list) and len(line) == 3)
                listing, start, end = line
                require(listing in listings or listing == "other")
                require(date.fromisoformat(start).isoformat() == start < end == date.fromisoformat(end).isoformat())
            require(not any(x[0] == "other" for x in lines) or all(x[0] == "other" for x in lines))

    @classmethod
    def advance(cls, previous, batch, listings):
        cls.validate(batch, listings)
        anchor = previous["rows"][:3]
        require(batch["as_of"] >= previous["as_of"] and batch["rows"][-3:] == anchor)
        require(len({encoded(row) for row in anchor}) == 3)
        additions = batch["rows"][:-3]
        seen = {encoded(row) for row in previous["rows"]}
        last = batch["as_of"]
        for row in additions:
            require(encoded(row) not in seen and last >= row[0] >= anchor[0][0])
            seen.add(encoded(row))
            last = row[0]
        rows = additions + previous["rows"]
        require(sum(row[1] for row in rows) == batch["usd_cents"])
        return {**previous, **batch, "rows": rows}

    @staticmethod
    def reviewed_spans(ledger):
        """Dates recovered from a truncated Paid drawer; never rewrite a transfer."""
        additions = ledger.get("reviewed_spans", {})
        if not additions:
            return set()
        require(isinstance(additions, dict))
        anchors = {hashlib.sha256(encoded(row)).hexdigest(): row for row in ledger["rows"]}
        spans = set()
        for key, lines in additions.items():
            require(key in anchors and isinstance(lines, list) and lines)
            require(all(line[0] in ledger["listings"] for line in anchors[key][2]))
            for listing, start, end in lines:
                require(listing in ledger["listings"] and (listing, start, end) not in spans)
                require(date.fromisoformat(start).isoformat() == start < end ==
                        date.fromisoformat(end).isoformat() <= ledger["as_of"])
                spans.add((listing, start, end))
        return spans

    @classmethod
    def sanitized(cls, ledger):
        spans = set()
        outside = 0
        for _, _, lines in ledger["rows"]:
            for listing, start, end in lines:
                if listing == "other":
                    outside += 1
                elif end <= ledger["as_of"]:
                    spans.add((listing, start, end))
        canceled = {tuple(s) for s in ledger["canceled"]}
        spans.update(cls.reviewed_spans(ledger))
        held = set(map(tuple, ledger.get("pending_review", [])))
        require(canceled <= spans and held <= spans and not held & canceled)
        # A disputed span is neither a cancellation nor occupancy. Keep it only
        # in the private ledger so older projection readers cannot count it.
        spans.difference_update(held)
        return dict(object="ops.calendar", source="airbnb.paid", schema_version=1,
                    as_of=ledger["as_of"], payout_rows=len(ledger["rows"]),
                    excluded_other_listing_lines=outside,
                    stays=[dict(listing_id=k, check_in=a, check_out=b,
                                canceled=(k, a, b) in canceled) for k, a, b in sorted(spans)])

    @staticmethod
    def for_owner(ledger, listings):
        amounts = []
        for sent, cents, lines in ledger["rows"]:
            if lines[0][0] == "other":
                continue
            ids = {line[0] for line in lines}
            require(all(len(listings.get(i, [])) == 1 for i in ids))
            amounts.append(dict(sent=sent, cents=cents, items=sorted(listings[i][0] for i in ids)))
        return amounts

    def commit(self, ledger, mirror):
        from .data_lake import DataLakeDriveMirror

        clean = self.sanitized(ledger)
        sha = hashlib.sha256(encoded(clean)).hexdigest()
        name = f"collected/airbnb-paid-{sha}.json"
        path = mirror._write(name, clean)
        require(hashlib.sha256(private_bytes(path)).hexdigest() == sha)
        require(DataLakeDriveMirror.from_settings(mirror.root).copy_path(path, calendar=True) == name)
        digest = hashlib.sha256(encoded(ledger)).hexdigest()
        private = mirror._write(f"collected/ledger-{digest}.json", ledger)
        require(hashlib.sha256(private_bytes(private)).hexdigest() == digest)
        # A single atomic pointer swap exposes the new revision. Never rewrite the original extract.
        mirror._write("collected/paid-head.json", digest)
        return sha
