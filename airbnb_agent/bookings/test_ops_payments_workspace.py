import os
from pathlib import Path
import subprocess
from unittest import skipUnless
from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import DamageDeposit, Invoice, InvoiceStatus, EmailDeliveryStatus
from .test_ops_guest_workspace import manager
from .test_signin_contracts import TEST_STORAGES
from .test_calendar_workspace import calendar_stay, calendar_reservation


def finance_manager():
    user = manager()
    user.user_permissions.add(Permission.objects.get(content_type__app_label="bookings", codename="change_invoice"))
    return user


def sample(number, **kw):
    return Invoice.objects.create(
        invoice_number=f"QA-{number}", recipient_name="=Synthetic", recipient_email="qa@example.test",
        subtotal_cents=2100, total_cents=2100, **kw,
    )


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   BOOKING_INQUIRY_RECIPIENTS=["ops@example.test"])
class PaymentWorkspaceTests(TestCase):
    def setUp(self):
        self.url = reverse("bookings:ops-payments")
        self.user = finance_manager()
        self.client.force_login(self.user)
        self.invoice = sample(1)
        self.key = f"invoice-{self.invoice.pk}"

    def action(self, action):
        return reverse("bookings:ops-payment-action-api", args=[self.key, action])

    def test_unsafe_or_unconfirmed_write_denied(self):
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        url = self.action("mark-paid")
        self.assertEqual(csrf.post(url, {"confirm": "mark-paid"}).status_code, 403)
        self.assertContains(self.client.post(url, follow=True), "Confirm the invoice action first")
        self.user.user_permissions.clear()
        self.assertEqual(self.client.post(url, HTTP_ACCEPT="application/json").status_code, 403)
        self.assertNotContains(self.client.get(self.url, {"transaction": self.key}), "Mark as paid")
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, InvoiceStatus.DRAFT)

    def test_admin_test_records_do_not_inflate_totals_or_allow_actions(self):
        inquiry = calendar_reservation(calendar_stay("sandbox"), is_admin_test=True)
        self.invoice.inquiry = inquiry
        self.invoice.save()
        self.assertEqual(self.client.get(self.url).context["total_results"], 0)
        self.assertEqual(self.client.post(self.action("send-invoice"), {"confirm": "send-invoice"}).status_code, 404)
        self.assertFalse(mail.outbox)

    def test_replay_and_foreign_redirect(self):
        url = self.action("mark-paid")
        response = self.client.post(url, {"confirm": "mark-paid", "return_to": "https://example.test"})
        self.assertTrue(response.url.startswith(self.url + "?"))
        self.assertEqual(self.client.post(url, HTTP_ACCEPT="application/json").status_code, 400)
        self.assertEqual(self.client.post(self.action("send-invoice"), HTTP_ACCEPT="application/json").status_code, 400)
        self.assertFalse(mail.outbox)

    def test_closed_invoice_not_reopened_by_delivery(self):
        def settled(*args, **kwargs):
            Invoice.objects.filter(pk=self.invoice.pk).update(status=InvoiceStatus.PAID)
            return 1

        with patch("bookings.services.send_mail", side_effect=settled):
            self.client.post(self.action("send-invoice"), {"confirm": "send-invoice"})
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, InvoiceStatus.PAID)
        self.assertEqual(self.invoice.email_status, EmailDeliveryStatus.SENT)

    def test_silent_mail_failure_is_not_success(self):
        with patch("bookings.services.send_mail", return_value=0):
            response = self.client.post(self.action("send-invoice"), {"confirm": "send-invoice"}, follow=True)
        self.assertContains(response, "Invoice email delivery failed")
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, InvoiceStatus.DRAFT)
        self.assertEqual(self.invoice.email_status, EmailDeliveryStatus.FAILED)

    def test_filters_control_all_pages_and_clear_stale_selection(self):
        sample(2)
        sample(3, status=InvoiceStatus.CANCELED)
        context = self.client.get(self.url, {"page_size": 1, "status": "Pending"}).context
        self.assertEqual(context["total_results"], 2)
        self.assertEqual(context["summary_cards"][1]["value"], "42.00 USD")
        page = self.client.get(context["pagination"]["next_url"]).context
        self.assertEqual(page["pagination"]["page_size"], 1)
        detail = self.client.get(page["rows"][0]["toggle_url"]).context
        self.assertEqual(detail["detail"]["id"], self.key)
        self.assertIn("page_size=1", detail["close_url"])
        self.assertIn("status=Pending", detail["close_url"])

    def test_invalid_range_never_broadens(self):
        for params in ({"date_from": "2026-02-31"}, {"date_to": "xyz"},
                       {"date_from": "2026-03-01", "date_to": "2026-02-28"}):
            page = self.client.get(self.url, params)
            self.assertTrue(page.context["filter_error"])
            self.assertEqual(page.context["total_results"], 0)
            self.assertEqual(self.client.get(reverse("bookings:ops-payments-api"), params).status_code, 400)

    def test_owner_reads_existing_calendar_history_not_invoice_revenue(self):
        from .test_calendar_paid import PaidHistoryTests
        from .calendar_mirror import CalendarAnalytics

        history = PaidHistoryTests()
        history.setUp()
        self.addCleanup(history.doCleanups)
        history.commit()
        with patch.object(CalendarAnalytics, "can_view_payouts", return_value=True):
            response = self.client.get(self.url, {"source": "airbnb"})
            self.assertIn("no-store", response["Cache-Control"])
            self.assertContains(response, "17.00 USD")
            self.assertNotContains(response, "21.00 USD")
            self.assertEqual(len(response.context["payouts"]["rows"]), 2)
            self.assertContains(self.client.get(self.url, {"source": "airbnb", "payout_search": "2022-05-08"}), "8.00 USD")
            history.store.pointer.write_text("invalid")
            self.assertContains(self.client.get(self.url, {"source": "airbnb"}), "history unavailable")
        self.assertEqual(Invoice.objects.count(), 1)

    def test_private_settlement_snapshot_and_download(self):
        from .calendar_mirror import CalendarAnalytics
        from .payment_settlements import AirbnbSettlements

        history, guest = matched_history(self)
        first = AirbnbSettlements.save_snapshot()
        self.assertEqual(first[1:], (3, 1))
        self.assertEqual(first, AirbnbSettlements.save_snapshot())
        path = history.mirror.root / f"prepared/payments-{first[0]}.json"
        self.assertFalse(path.stat().st_mode & 0o077)
        self.assertNotIn(guest.guest_name, path.read_text())
        with patch.object(CalendarAnalytics, "can_view_payouts", return_value=True):
            home = self.client.get(self.url)
            self.assertContains(home, "23.00 USD")
            self.assertNotContains(home, "No payments collected")
            direct = home.context["summary_cards"][0]
            self.assertEqual(direct["value"], "0.00 USD")
            self.assertEqual(direct["trend"], "0 completed direct payments")
            self.assertContains(self.client.get(self.url, {"date_to": "2022-05-03"}), "6.00 USD")
            rows = home.context["channel_summary"]["rows"]
            self.assertEqual([row.get("review") for row in rows], ["Cancellation", "Multiple lines", None])
            params = {"source": "airbnb", "statement": rows[-1]["reference"]}
            statement = self.client.get(self.url, params)
            self.assertIn("attachment", statement["Content-Disposition"])
            self.assertIn("no-store", statement["Cache-Control"])
            self.assertContains(statement, "6.00 USD")
            self.assertContains(statement, "not an Airbnb invoice")
            self.assertNotContains(statement, guest.guest_name)
            guest.pk = None
            guest.source_message_id = "host-duplicate"
            guest.save()
            self.assertEqual(self.client.get(self.url, params).status_code, 404)
            self.assertEqual(AirbnbSettlements.save_snapshot()[1:], (3, 0))
        self.assertEqual(self.client.get(self.url, params).status_code, 403)
        self.assertEqual(Invoice.objects.count(), 1)

    def test_reviewed_transfer_requires_exact_source_and_signed_balance(self):
        from hashlib import sha256
        from .calendar_paid import encoded
        from .calendar_mirror import CalendarAnalytics
        from .payment_settlements import AirbnbSettlements

        history, _ = matched_history(self)
        row = history.old["rows"][0]
        key = sha256(encoded(row)).hexdigest()
        parts = [
            dict(span=row[2][0], cents=-100, kind="adjustment", state="canceled"),
            dict(span=["123", "2022-05-08", "2022-05-09"], cents=1000,
                 kind="reservation", state="supplement"),
        ]

        def publish():
            data = {"schema_version": 1, "rows": {key: {"source": "host", "lines": parts}}}
            digest = sha256(encoded(data)).hexdigest()
            history.mirror._write(f"collected/payment-review-{digest}.json", data)
            history.mirror._write("collected/payment-review-head.json", digest)

        publish()
        with patch.object(CalendarAnalytics, "can_view_payouts", return_value=True):
            report = self.client.get(self.url, {"source": "airbnb"}).context["payouts"]
            self.assertEqual((report["total"], report["statements"]), ("23.00 USD", 2))
            params = {"source": "airbnb", "statement": report["rows"][0]["reference"]}
            doc = self.client.get(self.url, params)
            for label in ("-1.00 USD", "10.00 USD", "9.00 USD", "Cancellation related", "Additional Paid line"):
                self.assertContains(doc, label)
            self.assertNotContains(doc, "MLADIS guest record")
            self.assertNotContains(doc, "Private test name")
        self.assertEqual(self.client.get(self.url, params).status_code, 403)
        history.old.update(canceled=[], pending_review=[row[2][0]], reviewed_spans={key: [parts[1]["span"]]})
        history.commit()
        linked = AirbnbSettlements.project()["entries"][0]
        self.assertEqual(linked["reference"], params["statement"])
        self.assertIn("under review", linked["parts"][0]["note"])
        self.assertEqual(linked["parts"][1]["note"], "Matched to Calendar")
        history.old.update(canceled=[row[2][0]], pending_review=[], reviewed_spans={})
        history.commit()
        for field, wrong in (("state", "standard"), ("span", parts[1]["span"]),
                             ("cents", -101), ("kind", "reservation")):
            original = parts[0][field]
            parts[0][field] = wrong
            publish()
            with self.assertRaises(ValueError):
                AirbnbSettlements.project()
            parts[0][field] = original
        publish()
        row[1] += 1
        history.old["usd_cents"] += 1
        history.commit()
        self.assertEqual(AirbnbSettlements.project()["entries"][0]["review"], "Cancellation")
        history.mirror._write("collected/payment-review-head.json", "0" * 64)
        with self.assertRaises(OSError):
            AirbnbSettlements.project()
        self.assertEqual(Invoice.objects.count(), 1)

    def test_payout_navigation_filters_totals_and_download_beyond_page_one(self):
        from .calendar_mirror import CalendarAnalytics
        from .payment_settlements import AirbnbSettlements

        entries = [dict(sent="2022-05-01", cents=100, amount="1.00 USD", listing="A & B",
                        reference=str(i)) for i in range(26)]
        data = {"entries": entries + [dict(entries[0], listing="Other")], "as_of": "2022-05-10"}
        with patch.object(CalendarAnalytics, "can_view_payouts", return_value=True), patch.object(
                AirbnbSettlements, "project", return_value=data):
            params = dict(source="airbnb", payout_search="A & B", date_from="2022-04-01", page_size=25)
            report = self.client.get(self.url, params).context["payouts"]
            self.assertEqual((report["total"], report["statements"], len(report["visible"])), ("26.00 USD", 26, 25))
            last = self.client.get(report["pagination"]["last_url"]).context["payouts"]
            self.assertEqual(last["visible"], entries[-1:])
            self.assertEqual(last["dates"]["date_from"], params["date_from"])
            self.assertEqual(last["total"], report["total"])
            self.assertIn("attachment", self.client.get(self.url, dict(source="airbnb", statement="25"))["Content-Disposition"])
            end = self.client.get(self.url, dict(params, page=900, page_size=999)).context["payouts"]
            self.assertEqual((end["pagination"]["page"], len(end["visible"])), (3, 6))

    def test_inbox_access_and_no_post_without_csrf(self):
        url = self.url+"?source=notices"
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertNotContains(self.client.get(self.url), "Payout notices")
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        with patch("bookings.calendar_mirror.CalendarAnalytics.can_view_payouts", return_value=True):
            self.assertEqual(csrf.post(url).status_code, 403)

    def test_inbox_joins_without_counting_or_advancing_on_partial_mail(self):
        import json
        from .payout_notices import digest
        history, guest = matched_history(self)
        guest.source_message_id = "host-" + digest("HM12345678")
        guest.save()
        url = self.url+"?source=notices"
        stamp = 1797453042
        text = """Hoy tramitamos el pago de USD $6.00
Tu dinero se envió el 16 de diciembre y debería llegarte a más tardar el21 de diciembre de 2026.
ID de cobro
M-Test000000
Fixture Guest $6.00 USD
Alojamiento • 01/04/2022 - 03/04/2022
Stay (123)
HM12345678
Total pagado: $6.00 USD"""
        def post(**data):
            return self.client.post(url, {"scan": json.dumps(dict(mailbox="a"*64, **data))})
        before = history.store.current()
        with patch("bookings.calendar_mirror.CalendarAnalytics.can_view_payouts", return_value=True), \
                patch("bookings.payment_inbox.time.time", return_value=stamp):
            window = post().json()
            batch = dict(through=stamp, ids=["ab"], messages={})
            self.assertEqual(post(batch=batch).status_code, 409)
            self.assertEqual(post().json(), window)
            batch["messages"]["ab"] = dict(reference="b"*64, received=stamp, facts=text)
            self.assertEqual(post(batch=batch).json()["checked"], 1)
            self.assertEqual(post(batch=batch).status_code, 409)
            self.assertEqual(post().json()["seen"], ["ab"])
            from .payment_inbox import PayoutInbox
            backend = PayoutInbox()
            history.mirror._write("prepared/payout-notices.json", {
                "through": stamp, "records": backend.read()["records"]})
            self.assertEqual(len(backend.report()["rows"]), 1)
            page = self.client.get(url)
            self.assertContains(page, "6.00 USD")
            self.assertContains(page, "Review date")
            self.assertNotContains(page, "Fixture Guest")
            self.assertIn("no-store", page["Cache-Control"])
            self.assertEqual(history.store.current(), before)
            self.assertEqual(Invoice.objects.count(), 1)

    def test_ordinary_staff_cannot_see_airbnb_amounts(self):
        self.assertEqual(self.client.get(self.url, {"source": "airbnb"}).status_code, 403)
        self.assertNotContains(self.client.get(self.url), "Airbnb Paid")
        self.assertEqual(Client().get(reverse("bookings:invoice-print", args=[self.invoice.public_token]),
                                      {"download": "1"}).status_code, 403)


def matched_history(case):
    from .models import AirbnbGuestRecord
    from .test_calendar_paid import PaidHistoryTests

    history = PaidHistoryTests()
    history.setUp()
    case.addCleanup(history.doCleanups)
    history.old["rows"].append(["2022-05-03", 600, [["123", "2022-04-01", "2022-04-03"]]])
    history.old["usd_cents"] += 600
    history.commit()
    guest = AirbnbGuestRecord.objects.create(
        guest_name="Private test name", airbnb_listing_id="123", item=history.item,
        source_message_id="host-test", check_in="2022-04-01", check_out="2022-04-03",
    )
    return history, guest


@skipUnless(os.environ.get("MLADIS_PAYMENT_BROWSER") == "1", "Isolated browser only")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   BOOKING_INQUIRY_RECIPIENTS=["ops@example.test"])
class PaymentBrowser(StaticLiveServerTestCase):
    host = "127.0.0.1"

    @override_settings(MLADIS_WORKBOARD_OWNER_USERNAMES=["guest-manager"],
                       MLADIS_WORKBOARD_OWNER_EMAILS=["staff@example.test"])
    def test_controls(self):
        owner = finance_manager()
        owner.is_superuser = True
        owner.save()
        EmailAddress.objects.create(user=owner, email=owner.email, verified=True)
        matched_history(self)
        item = calendar_stay("qa-payment", bedrooms=3)
        for i in range(30):
            sample(i)
        for width in (1440, 834, 390):
            inquiry = calendar_reservation(item, status="new")
            sample(width, inquiry=inquiry)
            DamageDeposit.objects.create(item=item, inquiry=inquiry, email=inquiry.email, guest_name=inquiry.guest_name)
        root = Path(__file__).resolve().parents[2]
        subprocess.run([os.environ.get("QA_NODE", "node"), str(root / "frontend/tests/payments-workspace.test.cjs"),
                        os.environ["QA_OUTPUT"]], env={**os.environ, "QA_ORIGIN": self.live_server_url},
                       check=True, timeout=150)
        self.assertEqual(Invoice.objects.filter(status=InvoiceStatus.PAID).count(), 3)
        self.assertEqual(len(mail.outbox), 6)
