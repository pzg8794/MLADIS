"""Run the existing incremental Guests check without a browser or Codex."""
import base64
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
import fcntl
import json
import os
from pathlib import Path
import sys

import requests

from scripts import refresh_airbnb_guests as daily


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

    def search(self, query, expected):
        address = self.get("profile")["emailAddress"].lower()
        daily.check(address == expected and query.startswith(daily.QUERY + " after:"), "source")
        result = self.get("messages", q=query, maxResults=100)
        daily.check(not result.get("nextPageToken") and ("messages" in result or
                    result.get("resultSizeEstimate") == 0), "partial results")
        ids = [record["id"] for record in result.get("messages", [])]
        return dict(email=address, ids=ids, query=query, complete=True, notices={})

    def notice(self, key):
        record = self.get("messages/" + key, format="raw")
        daily.check(record["id"] == key, "message")
        raw = base64.urlsafe_b64decode(record["raw"] + "===")
        msg = BytesParser(policy=policy.default).parsebytes(raw)
        return dict(sender=str(msg["From"]), delivered=str(msg["Delivered-To"]),
                    authentication=str(msg["Authentication-Results"]), subject=str(msg["Subject"]),
                    received=int(record["internalDate"]) // 1000,
                    text=msg.get_body(preferencelist=("plain",)).get_content())


def collect(readers, addresses):
    plan = daily.run("plan", {})
    batch = dict(start=plan["start"], version=plan["version"])
    for role, query in plan["queries"].items():
        batch[role] = readers[role].search(query, addresses[role])
    selected = daily.run("select", batch)
    for role, positions in selected.items():
        for index in positions:
            key = batch[role]["ids"][index]
            batch[role]["notices"][key] = readers[role].notice(key)
    return daily.run("record", batch)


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
    with (box.folder / "daily.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        saved = json.loads(private_bytes(box.folder / "daily-private.json"))
        owners = {daily.digest(a.lower()): a.lower() for a in settings.MLADIS_WORKBOARD_OWNER_EMAILS}
        addresses = {role: owners[saved["bindings"][role]] for role in ("personal", "workspace")}
        daily.calendar()  # No Gmail calls if today's Paid or iCal prerequisites failed.
        with requests.Session() as session:
            session.trust_env = False
            result = collect({r: GmailReader(session, r) for r in addresses}, addresses)
        receipt = dict(feature_id="ops.guests.workspace", version=1, mode="linux",
                       checked_at=datetime.now(timezone.utc).isoformat(),
                       invocation=os.getenv("INVOCATION_ID"), **result)
        box._save(box.folder / "daily-linux.json", receipt)
        print(json.dumps(receipt))
        return 0 if result["advanced"] else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        # Never print mail, request URLs, headers, DB errors or credentials to journald.
        sys.exit("Guests incomplete: " + type(exc).__name__)
