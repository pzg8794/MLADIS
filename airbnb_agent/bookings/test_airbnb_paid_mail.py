import base64
from datetime import datetime, timedelta, timezone as utc
from email.message import EmailMessage
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from django.utils import timezone

from scripts import airbnb_paid_mail as worker
from scripts.airbnb_paid_export import checkpoint, run as validate_export, transfers
from .calendar_paid import encoded


class ExportMailTests(SimpleTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for sub in ["mail", "incoming", "prepared"]:
            (self.root/sub).mkdir(mode=0o700)
        self.put("lock", b"")
        self.put("mail/owner.sha256", sha256(b"123").hexdigest().encode())
        self.address = "staff@example.org"
        self.now = datetime.now(utc.utc)
        self.day = timezone.localdate().isoformat()
        self.url = ("https://airbnb-payments.s3.amazonaws.com/transaction_history/123/" + "a"*36 +
                    "?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Credential=test&X-Amz-Security-Token=test"
                    "&X-Amz-SignedHeaders=host&X-Amz-Expires=5400&X-Amz-Date=" +
                    self.now.strftime("%Y%m%dT%H%M%SZ") + "&X-Amz-Signature=" + "1"*64)
        self.mail = Mock()
        self.csv = b"Date,Type,Start date,End date,Listing,Currency,Amount,Paid out\n" + b"".join(
            (f"01/0{i}/2022,Payout,,,,USD,,1.00\n"
             f"01/0{i}/2022,Reservation,01/01/2022,01/03/2022,North,USD,1.00,\n").encode()
            for i in [4, 3, 2, 1])
        mapping = {"North": "1", "Outside": "other"}
        self.put("incoming/listings.json", encoded(mapping))
        self.put("incoming/checkpoint.json", encoded(checkpoint(dict(
            rows=transfers(self.csv, mapping)[1:], usd_cents=300, as_of="2022-01-03", listings=["1"], canceled=[]))))

    def put(self, name, data):
        (self.root/name).write_bytes(data)
        (self.root/name).chmod(0o600)

    def read(self, url=None, auth="pass", age=0):
        msg = EmailMessage()
        msg["From"] = "Airbnb <automated@airbnb.com>"
        msg["Authentication-Results"] = f"mx.google.com; dmarc={auth} header.from=airbnb.com"
        msg["Delivered-To"] = self.address
        msg["Subject"] = worker.SUBJECT
        msg.set_content("[" + (url or self.url) + "]")
        record = dict(id="abc", internalDate=int((self.now.timestamp()-age)*1000),
                      raw=base64.urlsafe_b64encode(msg.as_bytes()).decode())
        self.mail.get.side_effect = [dict(emailAddress=self.address), dict(messages=[dict(id="abc")]), record]
        return worker.run(self.root, self.mail, self.address, "1"*32)

    @patch.object(worker, "download")
    def test_control_and_retry(self, download):
        download.return_value = self.csv
        self.assertEqual(self.read(), "control_required")
        self.assertFalse((self.root/"incoming/ready.json").exists())
        self.assertEqual(self.read(), "control_required")
        download.assert_called_once_with(self.url)
        self.put(f"incoming/control-{self.day}.json", encoded(dict(as_of=self.day, usd_cents=400)))
        self.assertEqual(self.read(), "staged")
        validate_export(self.root, "b"*32)
        receipt = json.loads((self.root/"prepared"/f"verified-{self.day}.json").read_bytes())
        self.assertEqual(receipt["added"], 1)
        self.assertFalse(receipt["published"])
        self.assertEqual(self.read(), "already_checked")
        self.assertEqual(download.call_count, 1)
        self.assertFalse(list((self.root/"mail").glob("*.csv")))

    @patch.object(worker, "download")
    def test_delayed_control_after_link_expiry(self, download):
        download.return_value = self.csv
        self.assertEqual(self.read(), "control_required")
        self.put(f"incoming/control-{self.day}.json", encoded(dict(as_of=self.day, usd_cents=400)))
        self.mail.get.side_effect = [dict(emailAddress=self.address), dict(resultSizeEstimate=0)]
        self.assertEqual(worker.run(self.root, self.mail, self.address, "2"*32), "staged")
        self.assertEqual(download.call_count, 1)
        self.assertEqual((self.root/"incoming"/(self.day+".csv")).read_bytes(), self.csv)

    @patch.object(worker, "download")
    def test_cached_change_or_bad_control_cannot_advance(self, download):
        download.return_value = self.csv
        self.assertEqual(self.read(), "control_required")
        cache = next((self.root/"mail").glob("*.csv"))
        self.assertEqual(cache.stat().st_mode & 0o777, 0o600)
        self.put(f"incoming/control-{self.day}.json", encoded(dict(as_of=self.day, usd_cents=399)))
        with self.assertRaises(ValueError):
            self.read()
        cache.write_bytes(self.csv + b"bad")
        with self.assertRaises(ValueError):
            self.read()
        self.assertFalse((self.root/"incoming/ready.json").exists())

    @patch.object(worker, "download")
    def test_second_report_while_waiting_cannot_take_control(self, download):
        download.return_value = self.csv
        self.assertEqual(self.read(), "control_required")
        self.put(f"incoming/control-{self.day}.json", encoded(dict(as_of=self.day, usd_cents=400)))
        self.mail.get.side_effect = [dict(emailAddress=self.address), dict(messages=[dict(id="def")])]
        with self.assertRaises(ValueError):
            worker.run(self.root, self.mail, self.address, "2"*32)
        self.assertFalse((self.root/"incoming/ready.json").exists())

    @patch.object(worker, "download")
    def test_new_day_expires_cache_without_import(self, download):
        download.return_value = self.csv
        self.assertEqual(self.read(), "control_required")
        with patch.object(timezone, "localdate", return_value=timezone.localdate()+timedelta(days=1)):
            self.assertEqual(self.read(), "expired_unverified")
        self.assertFalse(list((self.root/"mail").glob("*.csv")))
        self.assertFalse((self.root/"incoming/ready.json").exists())

    @patch.object(worker, "download")
    def test_wrong_control_and_guest_fields_rejected(self, download):
        self.put(f"incoming/control-{self.day}.json", encoded(dict(as_of=self.day, usd_cents=300)))
        for raw in [self.csv, self.csv.replace(b"Type,", b"Guest,")]:
            download.return_value = raw
            with self.assertRaises(ValueError):
                self.read()
        self.assertFalse((self.root/"incoming/ready.json").exists())

    @patch.object(worker, "download")
    def test_replay_records_proof_without_staging(self, download):
        self.put(f"prepared/verified-{self.day}.json", encoded(dict(csv_sha256=sha256(self.csv).hexdigest(), rows=4)))
        download.return_value = self.csv
        self.assertEqual(self.read(), "verified_replay")
        self.assertEqual(self.read(), "already_checked")
        self.assertFalse((self.root/"incoming/ready.json").exists())
        self.assertNotIn(b"https:", (self.root/"mail"/sha256(b"abc").hexdigest()).read_bytes())

    @patch.object(worker, "download")
    def test_wrong_owner_forgery_stale_and_foreign_links(self, download):
        for change in [dict(age=5500), dict(auth="fail"), dict(url=self.url.replace("/123/", "/124/")),
                       dict(url=self.url.replace(".com/", ".com.example.org/")),
                       dict(url=self.url.replace("5400", "6000"))]:
            with self.subTest(field=list(change)), self.assertRaises(ValueError):
                self.read(**change)
        download.assert_not_called()

    @patch.object(worker.requests, "Session")
    def test_refuse_redirect(self, session):
        client = session.return_value.__enter__.return_value
        client.get.return_value.__enter__.return_value.status_code = 302
        with self.assertRaises(ValueError):
            worker.download(self.url)
        self.assertFalse(client.get.call_args.kwargs["allow_redirects"])
        self.assertFalse(client.trust_env)
