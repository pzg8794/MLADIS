"""Run the existing incremental Guests check without a browser or Codex."""
import base64
from datetime import datetime, timedelta, timezone
from email import policy
from email.parser import BytesParser
import fcntl
import json
import os
from pathlib import Path
import re
import sys

import requests

from scripts import refresh_airbnb_guests as daily


PAYOUT_QUERY = ('from:airbnb.com {subject:"te enviamos un cobro" subject:"payout was sent" '
                'subject:"we sent you a payout" subject:"payout has been sent" subject:"payout sent"}')


class GmailReader:
    """Access one Gmail account via its independently authorized systemd credential."""

    def __init__(self, session, role):
        self.session = session
        credential = Path(os.environ["CREDENTIALS_DIRECTORY"]) / ("gmail-" + role)
        grant = json.loads(credential.read_bytes())
        payload = {k: grant[k] for k in ("client_id", "client_secret", "refresh_token")}
        token = self.session.post("https://oauth2.googleapis.com/token",
                                  data=dict(payload, grant_type="refresh_token"),
                                  timeout=15, allow_redirects=False)
        daily.check(token.status_code == 200, "grant")
        auth = token.json()
        scope = set(auth["scope"].split())
        daily.check("https://www.googleapis.com/auth/gmail.readonly" in scope
                    and scope <= {"https://www.googleapis.com/auth/gmail.readonly", "openid",
                                  "https://www.googleapis.com/auth/userinfo.email"}, "grant scope")
        self.header = {"Authorization": "Bearer " + auth["access_token"]}

    def get(self, path, **params):
        response = self.session.get("https://gmail.googleapis.com/gmail/v1/users/me/" + path,
                                    params=params, headers=self.header, timeout=20, allow_redirects=False)
        daily.check(response.status_code == 200, "Gmail")
        return response.json()

    def search(self, query, expected, *, payouts=False):
        prefix = PAYOUT_QUERY if payouts else daily.QUERY
        address = self.get("profile")["emailAddress"].lower()
        daily.check(address == expected and re.fullmatch(re.escape(prefix) + r" after:[1-9][0-9]{9}", query),
                    "source")
        result = self.get("messages", q=query, maxResults=100)
        daily.check(not result.get("nextPageToken") and ("messages" in result or
                    result.get("resultSizeEstimate") == 0), "partial results")
        ids = [record["id"] for record in result.get("messages", [])]
        daily.check(len(ids) == len(set(ids)) <= 100 and
                    all(re.fullmatch("[1-9a-f][0-9a-f]{0,15}", key) for key in ids), "message ids")
        return dict(email=address, ids=ids, query=query, complete=True, notices={})

    def agent_mail(self, address, after, seen):
        # X-GM-MSGID is the decimal representation of Gmail's hexadecimal API id.
        # Keep the old cursor namespace so changing transports does not re-read mail.
        hits = self.search(f"{daily.QUERY} after:{after}", address)
        messages = {}
        for key in hits["ids"]:
            digest = daily.digest(str(int(key, 16)))
            messages[digest] = None if digest in seen else self.notice(key)
        return messages

    def payout_notice(self, key):
        data = self.get("messages/" + key, format="metadata",
                        metadataHeaders=["From", "Delivered-To", "Authentication-Results", "Subject", "Message-ID"])
        daily.check(data["id"] == key, "payout id")
        headers = {}
        # Preserve the first receiving-server authentication header.
        for header in data["payload"]["headers"]:
            headers.setdefault(header["name"].lower(), header["value"])
        return dict(sender=headers["from"], delivered=headers["delivered-to"],
                    authentication=headers["authentication-results"], subject=headers["subject"],
                    received=int(data["internalDate"]) // 1000, reference=headers["message-id"])

    def notice(self, key, *, payout=False):
        record = self.get("messages/" + key, format="raw")
        daily.check(record["id"] == key, "message")
        raw = base64.urlsafe_b64decode(record["raw"] + "===")
        msg = BytesParser(policy=policy.default).parsebytes(raw)
        part = msg.get_body(preferencelist=("plain",))
        if payout:
            return dict(reference=str(msg["Message-ID"]), text=part.get_content() if part else "")
        return dict(sender=str(msg["From"]), delivered=str(msg["Delivered-To"]),
                    authentication=str(msg["Authentication-Results"]), subject=str(msg["Subject"]),
                    received=int(record["internalDate"]) // 1000,
                    text=part.get_content())


def collect(readers, addresses, private_feed_ids, *, pending=None):
    plan = daily.run("plan", {})
    batch = dict(start=plan["start"], version=plan["version"])
    for role, query in plan["queries"].items():
        batch[role] = readers[role].search(query, addresses[role])
    selected = daily.run("select", batch)
    for role, positions in selected.items():
        for index in positions:
            key = batch[role]["ids"][index]
            batch[role]["notices"][key] = readers[role].notice(key)
    if pending:
        return daily.run("review", batch, agent_reader=readers["agent"].agent_mail,
                         private_feed_ids=private_feed_ids, pending=pending)
    return daily.run("record", batch, agent_reader=readers["agent"].agent_mail, private_feed_ids=private_feed_ids)


def verified_feeds(jobs, *, review=False):
    """Under the Calendar lock, bind private feeds to this release and DB refresh."""
    from bookings.calendar_paid import private_bytes
    from bookings.models import CalendarFeed

    from scripts.reconcile_guest_history import span

    payload = json.loads(private_bytes(jobs / "prepared/reservations.json"))
    receipt = payload["receipt"]
    checked = datetime.fromisoformat(receipt["checked_at"])
    current = datetime.now(timezone.utc)
    daily.check(current - timedelta(hours=2) <= checked <= current and
                receipt["release"] == os.environ["MLADIS_WORKER_RELEASE"] and
                re.fullmatch("[0-9a-f]{32}", receipt["invocation"]) and
                receipt["absent"] == 0 and payload["missing"] == [], "calendar receipt")
    expected = os.environ["MLADIS_LISTINGS"].split(",")
    feeds = list(CalendarFeed.objects.filter(is_active=True, item__is_active=True,
                 last_checked_at__range=(checked - timedelta(seconds=150), checked))
                 .values_list("item_id", "item__airbnb_listing_id"))
    daily.check(len(feeds) == len(set(expected)) == receipt["feeds"] > 0 and
                sorted(k for _, k in feeds) == sorted(expected), "calendar identity")
    pending, keys, stays = {}, set(), set()
    for row in payload["active"]:
        key, stay = row["key"], span(row["span"], expected)
        daily.check(row["status"] in {"review", "server_link", "reviewed_reference"}
                    and re.fullmatch("host-[0-9a-f]{64}", key or "")
                    and key not in keys and stay not in stays, "ambiguous calendar")
        keys.add(key)
        stays.add(stay)
        if row["status"] == "review":
            pending[key] = list(stay)
    daily.check(len(keys) == receipt["reserved"] and len(pending) == receipt["pending"]
                and len(keys) - len(pending) == receipt["matched"], "calendar counts")
    ids = frozenset(pk for pk, _ in feeds)
    if review:
        return ids, pending
    daily.check(not pending, "pending reservations")
    return ids


def main():
    import django
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    django.setup()
    from bookings.calendar_paid import private_bytes
    from bookings.guest_gmail import GuestMailbox
    from django.conf import settings
    from django.db import connection

    db = Path.cwd() / "db.sqlite3"
    daily.check(db == db.resolve() and db.is_file() and connection.vendor == "sqlite"
                and db == Path(connection.settings_dict["NAME"]), "local binding")
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA query_only=ON")
    box = GuestMailbox()
    jobs = Path.home() / ".mladis-jobs"
    with (box.folder / "daily.lock").open("a") as lock, (jobs / "calendar.lock").open("rb") as feeds:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(feeds, fcntl.LOCK_SH | fcntl.LOCK_NB)
        feed_ids, pending = verified_feeds(jobs, review=True)
        saved = json.loads(private_bytes(box.folder / "daily-private.json"))
        owners = {daily.digest(a.lower()): a.lower() for a in settings.MLADIS_WORKBOARD_OWNER_EMAILS}
        addresses = {role: owners[saved["bindings"][role]] for role in ("personal", "workspace")}
        addresses["agent"] = settings.EMAIL_HOST_USER.lower()
        daily.check(addresses["agent"] and len(set(addresses.values())) == 3 and
                    daily.digest(addresses["agent"]) == saved["bindings"]["agent"], "agent binding")
        # A new reservation can precede payout. Only read-only triage may use older Paid data.
        daily.calendar(feed_ids, require_today=not pending)
        with requests.Session() as session:
            session.trust_env = False
            result = collect({r: GmailReader(session, r) for r in addresses}, addresses, feed_ids,
                             pending=pending)
        receipt = dict(feature_id="ops.guests.workspace", version=1, mode="linux",
                       checked_at=datetime.now(timezone.utc).isoformat(),
                       invocation=os.getenv("INVOCATION_ID"), **result)
        box._save(box.folder / "daily-linux.json", receipt)
        print(json.dumps(receipt))
        return 0 if result["advanced"] else 2


def scheduled():
    with Path(".mladis-code-only/lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        release = json.loads(Path(".mladis-release-identity.json").read_bytes())["commit_sha"]
        daily.check(re.fullmatch("[0-9a-f]{32}", os.environ["INVOCATION_ID"]) and
                    re.fullmatch("[0-9a-f]{40}", release) and release == os.environ["MLADIS_WORKER_RELEASE"]
                    and not Path(".mladis-code-only/pending.json").exists(), "release")
        return main()


if __name__ == "__main__":
    try:
        sys.exit(scheduled())
    except Exception as exc:
        # Never print mail, request URLs, headers, DB errors or credentials to journald.
        sys.exit("Guests incomplete: " + type(exc).__name__)
