"""Pull the private, reduced Linux notice projection. No SSH in web requests."""
from datetime import date
import fcntl
import json
from pathlib import Path
import re
import shlex
import subprocess
import time

from .calendar_paid import private_bytes, require


# Calendar-only pulls stay payout-only. Guests additionally receives sealed objects.
CHECK_WORKER = """
import json, pathlib, os, sys, subprocess
folder = pathlib.Path.home()/".mladis-jobs"/"notices"
path = folder/"cursor.json"
for p in (folder.parent, folder, path):
    if p.resolve()!=p or p.stat().st_uid!=os.getuid() or p.stat().st_mode & 0o077: sys.exit(1)
state=json.loads(path.read_bytes())
current=subprocess.check_output(["systemctl","show","mladis-airbnb-notices.service","-p","InvocationID","--value"],text=True)
if current.strip()!=state["receipt"]["invocation"] or state["receipt"]["paid_updated"]: sys.exit(1)
"""
EXPORT = CHECK_WORKER + """
print(json.dumps(dict(through=state["payout_through"],records=state["payout_details"])))
"""


def validate(data):
    require(set(data) == {"through", "records"} and isinstance(data["records"], dict))
    require(type(data["through"]) is int and time.time()-7200 <= data["through"] <= time.time()+60)
    for key, row in data["records"].items():
        require(re.fullmatch("(review-)?[a-f0-9]{64}", key))
        if row.get("review") is True:
            row.clear()
            row["review"] = True
            continue
        require(not key.startswith("review-") and set(row) == {"parts", "usd_cents", "sent", "expected"})
        require(0 <= (date.fromisoformat(row["expected"]) - date.fromisoformat(row["sent"])).days <= 31)
        require(type(row["usd_cents"]) is int and isinstance(row["parts"], list) and row["parts"])
        keys = set()
        for part in row["parts"]:
            require(set(part) == {"span", "key", "cents"} and re.fullmatch("host-[a-f0-9]{64}", part["key"]))
            require(part["key"] not in keys and type(part["cents"]) is int and part["cents"] > 0)
            keys.add(part["key"])
            listing, start, end = part["span"]
            require(re.fullmatch("[0-9]{1,22}", listing) and date.fromisoformat(start) < date.fromisoformat(end))
        require(sum(p["cents"] for p in row["parts"]) == row["usd_cents"])


def pull(mirror, *, pipeline=None):
    binding = mirror.root / "collected" / "notice-worker.json"
    if not binding.exists() and not binding.is_symlink():
        return None
    config = json.loads(private_bytes(binding))
    host = config["host"]
    require(re.fullmatch("[a-z][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*", host))
    prev = None
    dest = mirror.root / "prepared" / "payout-notices.json"
    require(dest.parent.resolve() == dest.parent and dest.parent.stat().st_uid == binding.stat().st_uid
            and not dest.parent.stat().st_mode & 0o077)
    with binding.open("rb") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        export = EXPORT
        if pipeline:
            export = CHECK_WORKER + """
print(json.dumps(dict(through=state["payout_through"], records=state["payout_details"],
    publication=state.get("publication"), register=state["guest_register"], invocation=current.strip(),
    envelopes=state["envelopes"], matches={k: v["match"] for k,v in state["reservations"].items()})))
"""
        raw = subprocess.check_output([
            "/usr/bin/ssh", "-T", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
            "-o", "StrictHostKeyChecking=yes", "-o", "UpdateHostKeys=no", "-o", "ConnectTimeout=7",
            "-i", str(Path.home()/".ssh/google_compute_engine"), host,
            "python3 -B -c " + shlex.quote(export)
        ], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        require(len(raw) <= 4_000_000)
        data = json.loads(raw)
        if pipeline:
            publication = data.pop("publication")
            register, invocation = data.pop("register"), data.pop("invocation")
            envelopes, matches = data.pop("envelopes"), data.pop("matches")
        validate(data)
        if dest.exists() or dest.is_symlink():
            prev = json.loads(private_bytes(dest))
            require(data["through"] >= prev["through"])
            require(data == prev or data["through"] > prev["through"])
            for key, row in prev["records"].items():
                require(data["records"][key] == row or data["records"][key] == {"review": True})
        if pipeline:
            pipeline(data, envelopes, matches, register=register, invocation=invocation, publication=publication)
        if dest.exists() and data == prev:
            return "unchanged"
        mirror._write("prepared/" + dest.name, data)
        require(json.loads(private_bytes(dest)) == data)
        return "updated"
