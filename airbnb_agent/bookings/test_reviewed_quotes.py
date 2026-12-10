from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail, signing
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import (
    BookableItem, BookingCategory, BookingInquiry, BookingStatus, DamageDeposit, ReservationPaymentHold, SiteSettings,
)
from .reviewed_quotes import ReviewedQuoteService


def issue_fixture_quote(inquiry, *, stay_cents=17825):
    staff, _ = get_user_model().objects.get_or_create(username="quote-fixture-staff", defaults={"is_staff": True})
    return ReviewedQuoteService.issue(
        inquiry, user=staff, stay_cents=stay_cents, note="All required stay fees included.",
        review_key=ReviewedQuoteService.review_key(inquiry, SiteSettings.current()),
    )


def open_fixture_quote(client, inquiry):
    token = signing.dumps([inquiry.pk, inquiry.reviewed_quote["revision"]], salt=ReviewedQuoteService.TOKEN_SALT)
    return client.get(reverse("bookings:reviewed-quote-link", args=[token]), follow=True)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", DEPOSIT_AMOUNT_CENTS=20000)
class ReviewedQuoteHandoffTests(TestCase):
    def setUp(self):
        self.stay = BookableItem.objects.create(
            slug="quote-fixture-stay", name="G-101 test stay", is_active=True,
            category=BookingCategory.STAY, short_description="Fixture", max_guests=7,
        )
        self.guest = get_user_model().objects.create_user("quote-guest", email="guest@example.com")
        self.staff = get_user_model().objects.create_user("quote-staff", is_staff=True)
        self.inquiry = BookingInquiry.objects.create(
            item=self.stay, guest_name="Fixture Guest", email="guest@example.com", guests=2,
            check_in=timezone.localdate() + timedelta(days=14), check_out=timezone.localdate() + timedelta(days=17),
        )
        self.staff_client = Client()
        self.staff_client.force_login(self.staff)
        self.staff_url = reverse("bookings:ops-reservation-quote", args=[self.inquiry.pk])
        self.quote_url = reverse("bookings:reviewed-quote", args=[self.inquiry.pk])
        self.checkout_url = reverse("bookings:reservation-payment-checkout")

    def send_quote(self):
        preview = self.staff_client.get(self.staff_url)
        self.assertContains(preview, "Refundable damage deposit hold")
        data = {
            "review_key": preview.context["form"]["review_key"].value(),
            "stay_amount": "178.25", "note": "Includes all required stay fees.",
        }
        return self.staff_client.post(self.staff_url, data, follow=True)

    def checkout_data(self, inquiry):
        return {
            "inquiry_id": inquiry.pk, "quote_revision": inquiry.reviewed_quote["revision"],
            "payment_choice": "combined", "property_rules_accepted": "1", "damage_terms_accepted": "1",
        }

    def assert_no_payment(self):
        self.assertFalse(DamageDeposit.objects.exists())
        self.assertFalse(ReservationPaymentHold.objects.exists())

    def test_staff_sends_private_quote_and_guest_reads_it_without_payment(self):
        self.assertNotEqual(self.client.get(self.staff_url).status_code, 200)
        response = self.send_quote()
        self.assertContains(response, "Reviewed quote sent to the guest.")
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, BookingStatus.QUOTED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.inquiry.email])
        link = next(line for line in mail.outbox[0].body.splitlines() if line.startswith("http"))
        self.assertNotIn(self.inquiry.email, link)
        self.assertEqual(self.client.get(self.quote_url).status_code, 404)
        guest_quote = self.client.get(urlsplit(link).path, follow=True)
        self.assertContains(guest_quote, "178.25 USD")
        self.assertContains(guest_quote, "200.00 USD")
        self.assertContains(guest_quote, "378.25 USD")
        self.assertContains(guest_quote, "Includes all required stay fees.")
        self.assertContains(guest_quote, "The inquiry and quote do not charge or authorize your card.")
        self.assertEqual(guest_quote.headers["Referrer-Policy"], "no-referrer")
        self.assertIn("no-store", guest_quote.headers["Cache-Control"])
        self.assertEqual(guest_quote.request["PATH_INFO"], self.quote_url)
        self.assert_no_payment()

    def test_account_link_belongs_only_to_direct_owner(self):
        self.inquiry.user = self.guest
        self.inquiry.save(update_fields=["user"])
        issue_fixture_quote(self.inquiry)
        self.client.force_login(self.guest)
        payload = self.client.get(reverse("bookings:account-summary-api")).json()
        self.assertEqual(payload["reservations"][0]["reviewed_quote_url"], self.quote_url)
        self.assertContains(self.client.get(self.quote_url), "Continue to checkout")
        other = get_user_model().objects.create_user("other-guest", email=self.guest.email)
        self.client.force_login(other)
        self.assertEqual(self.client.get(self.quote_url).status_code, 404)

    def test_inquiry_with_no_review_or_stale_request_cannot_start_checkout(self):
        response = self.client.post(self.checkout_url, {"inquiry_id": self.inquiry.pk}, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 403)
        inquiry = issue_fixture_quote(self.inquiry)
        open_fixture_quote(self.client, inquiry)
        self.inquiry.guests = 3
        self.inquiry.save(update_fields=["guests"])
        response = self.client.post(self.checkout_url, self.checkout_data(inquiry), HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 409)
        self.assert_no_payment()

    def test_checkout_requires_viewing_latest_revision_and_explicit_acceptance(self):
        self.inquiry.user = self.guest
        self.inquiry.save(update_fields=["user"])
        inquiry = issue_fixture_quote(self.inquiry)
        self.client.force_login(self.guest)
        data = self.checkout_data(inquiry)
        self.assertEqual(self.client.post(self.checkout_url, data, HTTP_ACCEPT="application/json").status_code, 409)
        self.client.get(self.quote_url)
        data["damage_terms_accepted"] = ""
        self.assertEqual(self.client.post(self.checkout_url, data, HTTP_ACCEPT="application/json").status_code, 409)
        self.assert_no_payment()

    @patch("bookings.services.stripe.Customer.create", return_value=SimpleNamespace(id="cus_test_quote"))
    @patch("bookings.services.stripe.checkout.Session.create", return_value=SimpleNamespace(
        id="cs_test_quote", url="https://checkout.stripe.test/fixture",
    ))
    def test_checkout_uses_reviewed_amounts_even_if_config_changes(self, checkout, _customer):
        inquiry = issue_fixture_quote(self.inquiry)
        self.assertContains(open_fixture_quote(self.client, inquiry), "378.25 USD")
        with self.settings(DEPOSIT_AMOUNT_CENTS=27500, STRIPE_SECRET_KEY="sk_test_quote"):
            response = self.client.post(self.checkout_url, self.checkout_data(inquiry))
        self.assertRedirects(response, "https://checkout.stripe.test/fixture", fetch_redirect_response=False)
        self.assertEqual(checkout.call_count, 1)
        self.assertEqual(DamageDeposit.objects.get().amount_cents, 20000)
        self.assertEqual(ReservationPaymentHold.objects.get().amount_cents, 17825)
        inquiry.refresh_from_db()
        self.assertIn("checkout_started_at", inquiry.reviewed_quote)
        self.assertTrue(inquiry.required_documents_accepted)
        self.assertFalse(ReviewedQuoteService.can_issue(inquiry))

    @patch("bookings.reviewed_quotes.send_mail", side_effect=RuntimeError("fixture transport failed"))
    def test_email_failure_is_visible_and_quote_remains_available_to_retry(self, _send):
        self.assertContains(self.send_quote(), "Quote saved, but the email was not sent.")
        self.inquiry.refresh_from_db()
        self.assertTrue(ReviewedQuoteService.is_current(self.inquiry))
        self.assert_no_payment()

    def test_status_action_does_not_issue_a_quote(self):
        response = self.staff_client.post(
            reverse("bookings:ops-reservation-status-api", args=[self.inquiry.pk]),
            {"status": "quoted"}, content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, BookingStatus.NEW)
        self.assert_no_payment()

    def test_new_revision_replaces_the_previous_link(self):
        self.send_quote()
        self.inquiry.refresh_from_db()
        previous = self.inquiry.reviewed_quote["revision"]
        old_link = next(line for line in mail.outbox[-1].body.splitlines() if line.startswith("http"))
        self.send_quote()
        self.inquiry.refresh_from_db()
        self.assertNotEqual(self.inquiry.reviewed_quote["revision"], previous)
        self.assertEqual(self.client.get(urlsplit(old_link).path).status_code, 404)
        self.assert_no_payment()

    def test_revised_rules_require_a_new_quote_before_checkout(self):
        inquiry = issue_fixture_quote(self.inquiry)
        open_fixture_quote(self.client, inquiry)
        site = SiteSettings.current()
        site.property_rules_body += "\n\nUpdated fixture rule."
        site.save(update_fields=["property_rules_body"])
        result = self.client.post(self.checkout_url, self.checkout_data(inquiry), HTTP_ACCEPT="application/json")
        self.assertEqual(result.status_code, 409)
        self.assertIn("terms changed", result.json()["message"])
        self.assert_no_payment()
