"""Shared work-order version contract. No Django initialization on the worker."""
import hashlib
import json
import re
from datetime import date
from uuid import NAMESPACE_URL, UUID, uuid5

FEATURE = "ops.maintenance.workspace"
REPO = "pzg8794/MLADIS-Maintenance"


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def require(ok, message="Invalid maintenance evidence"):
    if not ok:
        raise ValueError(message)


def identity(feature):
    return str(uuid5(NAMESPACE_URL, "https://github.com/pzg8794/MLADIS/work-orders/" + feature))


def validate_catalogue(catalog):
    require(catalog["schema"] == 2 and catalog["feature"] == FEATURE)
    require(type(catalog["manual_rate_usd"]) is int and catalog["manual_rate_usd"] > 0)
    covered = set()
    for row in catalog["orders"]:
        key = row["id"]
        ids = [key, *row["covers"]]
        require(re.fullmatch("[a-z0-9_.]+", key) and not covered.intersection(ids)
                and len(set(ids)) == len(ids) and row["revisions"]
                and all(re.fullmatch("[0-9a-f]{40}", r) for r in [catalog["ledger"], *row["revisions"]]))
        date.fromisoformat(row["estimate_date"])
        require(isinstance(row["jobs"], list) and row["jobs"])
        names = set()
        for job in row["jobs"]:
            hours = job["hours"]
            name = job["title"].strip().casefold()
            require(name and name not in names and isinstance(hours, list) and len(hours) == 2
                    and all(type(n) is int for n in hours) and 0 < hours[0] <= hours[1])
            names.add(name)
        covered.update(ids)


def projection(data, row, rate):
    require(data["feature_id"] == row["id"] and data["maintenance_event_id"] == identity(row["id"]))
    return dict(data, jobs=row["jobs"], covers=row["covers"], revisions=row["revisions"],
                estimate_date=row["estimate_date"], manual_rate_usd=rate)


def version(data, previous, *, closed, label=None):
    key = str(UUID(data["maintenance_event_id"]))
    seq = previous.get("completion", 0)
    if data["work_type"] == "website":
        require(key == identity(data["feature_id"]) and data["jobs"] and data["revisions"],
                "Missing feature identity or evidence")
        complete = data["status"] == "done"
        label = "Website: " + data["feature_id"]
    else:
        complete = (data["status"] in closed and bool(data["pictures"])
                    and bool(data["description"]) and (data["status"] != "archived" or previous.get("complete", False)))
    tag = title = ""
    if complete and not previous.get("complete"):
        seq += 1
        tag = f"work-orders/{key}/v{seq:03d}"
        title = f"WO-{key[:8].upper()} · {label} · {data['updated_at'][:10]} · v{seq:03d}"
    return dict(feature=FEATURE, id=key, revision=previous.get("revision", 0) + 1,
                completion=seq, complete=complete, release=tag, snapshot=digest(encode(data))), title
