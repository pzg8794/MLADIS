"""Fetch requested host exports, never infer the independent Paid control from email."""
import base64
from datetime import datetime, timezone as utc
from email import policy
from email.parser import BytesParser
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.parse import parse_qs, urlsplit

import requests
from django.conf import settings
from django.utils import timezone

from bookings.calendar_paid import encoded, private_bytes, require
from scripts.airbnb_paid_export import checked_rows, validate
from scripts.refresh_airbnb_guests import verify_sender
from scripts.refresh_guests_linux import GmailReader


SUBJECT = "Ya puedes descargar tu informe de ingresos"
HOST = "airbnb-payments.s3.amazonaws.com"
MAX_BYTES = 8_000_000


def report_link(record, address, owner_hash, now):
    received = int(record["internalDate"]) // 1000
    require(now - 5400 < received <= now + 60)
    msg = BytesParser(policy=policy.default).parsebytes(base64.urlsafe_b64decode(record["raw"] + "==="))
    require(len(msg.get_all("From", [])) == 1 and str(msg["Subject"]) == SUBJECT)
    require(msg["From"].addresses[0].addr_spec == "automated@airbnb.com")
    verify_sender(dict(sender=str(msg["From"]), authentication=str(msg["Authentication-Results"]),
                       delivered=str(msg["Delivered-To"])), address)
    body = msg.get_body(preferencelist=("plain",)).get_content()
    links = set(re.findall(r"\[(https://airbnb-payments\.s3\.amazonaws\.com/[^\s\]]+)\]", body))
    require(len(links) == 1)
    url = links.pop()
    parts = urlsplit(url)
    require(parts.netloc == HOST and not parts.fragment)
    match = re.fullmatch(r"/transaction_history/([0-9]+)/[a-f0-9-]{36}", parts.path)
    require(match and sha256(match[1].encode()).hexdigest() == owner_hash)
    params = parse_qs(parts.query, strict_parsing=True, keep_blank_values=True, max_num_fields=7)
    require(set(params) == {"X-Amz-" + k for k in
            ("Date", "Algorithm", "Signature", "Expires", "Credential", "Security-Token", "SignedHeaders")})
    require(params["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"] and params["X-Amz-SignedHeaders"] == ["host"])
    require(re.fullmatch("[a-f0-9]{64}", params["X-Amz-Signature"][0]))
    issued = datetime.strptime(params["X-Amz-Date"][0], "%Y%m%dT%H%M%SZ").replace(tzinfo=utc.utc)
    life = int(params["X-Amz-Expires"][0])
    require(0 < life <= 5400 and now - life < issued.timestamp() <= now + 60)
    require(abs(issued.timestamp()-received) < 300 and timezone.localdate(issued) == timezone.localdate())
    return url


def download(url):
    # Never forward Google headers, cookies or proxy credentials. Never log exceptions with URLs.
    with requests.Session() as client:
        client.trust_env = False
        with client.get(url, stream=True, allow_redirects=False, timeout=(5, 20)) as response:
            require(response.status_code == 200)
            data = bytearray()
            for chunk in response.iter_content(65536):
                require(len(data) + len(chunk) <= MAX_BYTES)
                data.extend(chunk)
            return bytes(data)


def publish(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
        os.link(f.name, path)


def stage(folder, raw, day):
    """Reconcile exact replays or require an operator control before handing off."""
    inbox = folder / "incoming"
    listing = json.loads(private_bytes(inbox/"listings.json"))
    digest = sha256(raw).hexdigest()
    verified = folder/"prepared"/f"verified-{day}.json"
    if verified.exists():
        prior = json.loads(private_bytes(verified))
        require(prior["csv_sha256"] == digest)
        return "verified_replay", prior["rows"]
    rows = checked_rows(raw, day, json.loads(private_bytes(inbox/"checkpoint.json")), listing)
    ticket = inbox/f"control-{day}.json"
    if not ticket.exists():
        return "control_required", len(rows)
    control = json.loads(private_bytes(ticket))
    require(set(control) == {"as_of", "usd_cents"} and control["as_of"] == day)
    control["csv_sha256"] = digest
    validate(raw, control, json.loads(private_bytes(inbox/"checkpoint.json")), listing)
    require(not Path("/run/mladis-maintenance").exists())
    for file, content in [(inbox/f"{day}.csv", raw), (inbox/"ready.json", encoded(control))]:
        if file.exists():
            require(private_bytes(file) == content)
        else:
            publish(file, content)
    return "staged", len(rows)


def resume(folder, day, invocation, unseen, owner):
    """Only authenticated, shape-checked reports are cached. Never cache the URL."""
    state = folder/"mail"
    with (folder/"lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(timezone.localdate().isoformat() == day and not Path("/run/mladis-maintenance").exists())
        pending = list(state.glob("*.waiting"))
        require(len(pending) <= 1)
        if not pending:
            return None
        waiting = pending[0]
        require(re.fullmatch("[a-f0-9]{64}", waiting.stem))
        receipt = json.loads(private_bytes(waiting))
        if "as_of" not in receipt:  # Legacy receipt: still needs a fresh signed download.
            return None
        cache = waiting.with_suffix(".csv")
        marker = waiting.with_suffix("")
        require(receipt["as_of"] <= day and receipt["owner_sha256"] == owner)
        if cache.exists():
            raw = private_bytes(cache)
            require(sha256(raw).hexdigest() == receipt["csv_sha256"])
        if marker.exists():
            require(json.loads(private_bytes(marker))["csv_sha256"] == receipt["csv_sha256"])
        elif receipt["as_of"] == day:
            require(unseen <= {marker.name})
            if not cache.exists():
                return None  # interrupted before saving; retry the original authenticated message
            if not (folder/"incoming"/f"control-{day}.json").exists():
                return "control_required"
            status, count = stage(folder, raw, day)
            require(status in {"staged", "verified_replay"} and count == receipt["rows"])
            publish(marker, encoded(dict(receipt, status=status, invocation=invocation,
                                          checked_at=timezone.now().isoformat())))
        else:
            publish(marker, encoded(dict(receipt, status="expired_unverified")))
        cache.unlink(missing_ok=True)
        waiting.unlink()
        return json.loads(private_bytes(marker))["status"]


def run(folder, reader, address, invocation):
    require(re.fullmatch("[a-f0-9]{32}", invocation))
    now = int(time.time())
    day = timezone.localdate().isoformat()
    require(reader.get("profile")["emailAddress"].lower() == address)
    query = f'from:automated@airbnb.com subject:"{SUBJECT}" after:{now-5400} -in:spam -in:trash'
    results = reader.get("messages", q=query, maxResults=10)
    require(not results.get("nextPageToken"))
    ids = [m["id"] for m in results.get("messages", [])]
    require(all(re.fullmatch("[0-9a-f]{1,16}", k) for k in ids))
    state = folder/"mail"
    owner = private_bytes(state/"owner.sha256").decode().strip()
    pending = [k for k in ids if not (state/sha256(k.encode()).hexdigest()).exists()]
    require(ids or results.get("resultSizeEstimate") == 0)
    resumed = resume(folder, day, invocation, {sha256(k.encode()).hexdigest() for k in pending}, owner)
    if resumed:
        return resumed
    if not pending:
        return "already_checked" if ids else "no_export"
    require(len(pending) == 1)
    key = pending[0]
    marker = state/sha256(key.encode()).hexdigest()
    waiting = marker.with_suffix(".waiting")
    require(not list(state.glob("*.waiting")) or waiting.exists())
    record = reader.get("messages/" + key, format="raw")
    require(record["id"] == key)
    url = report_link(record, address, owner, now)
    raw = download(url)
    with (folder/"lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(timezone.localdate().isoformat() == day and not Path("/run/mladis-maintenance").exists())
        if waiting.exists():
            require(json.loads(private_bytes(waiting))["csv_sha256"] == sha256(raw).hexdigest())
        status, count = stage(folder, raw, day)
        receipt = dict(as_of=day, owner_sha256=owner, invocation=invocation,
                       checked_at=timezone.now().isoformat(), status=status,
                       rows=count, csv_sha256=sha256(raw).hexdigest(), published=False)
        if status == "control_required":
            if not waiting.exists():
                publish(waiting, encoded(receipt))
            if "as_of" in json.loads(private_bytes(waiting)):
                publish(waiting.with_suffix(".csv"), raw)
        else:
            publish(marker, encoded(receipt))
            waiting.unlink(missing_ok=True)
        return status


if __name__ == "__main__":
    settings.configure(USE_TZ=True, TIME_ZONE="America/New_York")
    try:
        with requests.Session() as session:
            session.trust_env = False
            address = json.loads((Path(os.environ["CREDENTIALS_DIRECTORY"])/"mailboxes").read_bytes())["workspace"]
            print(run(Path.home()/".mladis-jobs"/"paid-export", GmailReader(session, "workspace"),
                      address, os.environ["INVOCATION_ID"]))
    except Exception as exc:
        sys.exit("Paid email held: " + type(exc).__name__)
