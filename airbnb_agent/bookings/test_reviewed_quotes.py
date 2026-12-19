from datetime import timedelta
import json
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

import stripe

from django.contrib.auth import get_user_model
from django.core import mail, signing
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import (
    BookableItem, BookingCategory, BookingInquiry, BookingStatus, DailyPriceOverride, DamageDeposit, DepositProvider, DepositStatus,
    ReservationPaymentHold, SiteSettings,
)
from .reviewed_quotes import ReviewedQuoteService
from .services import BookingEmailService, DamageDepositService, PaymentAuthorization, ReservationPaymentHoldService


def issue_fixture_quote(inquiry, *, stay_cents=17825):
    staff, _ = get_user_model().objects.get_or_create(username="quote-fixture-staff", defaults={"is_staff": True})
    return ReviewedQuoteService.issue(
        inquiry, user=staff, stay_cents=stay_cents, note="All required stay fees included.",
        review_key=ReviewedQuoteService.review_key(inquiry, SiteSettings.current()),
    )


def open_fixture_quote(client, inquiry):
    token = signing.dumps([inquiry.pk, inquiry.reviewed_quote["revision"]], salt=ReviewedQuoteService.TOKEN_SALT)
    return client.get(reverse("bookings:reviewed-quote-link", args=[token]), follow=True)


class PaymentAuthorizationPersistenceTests(TestCase):
    def test_guarded_update_refreshes_canonical_snapshot_without_confirmation_or_resave(self):
        from .data_lake import DataLakeObjectStateWriter

        with TemporaryDirectory() as root, override_settings(
            MLADIS_DATASTORE_ROOT=root, MLADIS_DATASTORE_LIVE_SYNC_DRIVE=False,
        ):
            writer = DataLakeObjectStateWriter.from_settings()
            for model in (DamageDeposit, ReservationPaymentHold):
                with self.subTest(model=model):
                    record = self.record(model)
                    payment = self.payment(record, status="processing")
                    with patch.object(model, "save", side_effect=AssertionError("Financial fields must not be resaved")):
                        payment.persist()
                    self.assertFalse(payment.successful)
                    snapshot = json.loads(writer.layout.object_path(record).read_text())
                    self.assertEqual(snapshot["collection"], "object_states")
                    self.assertEqual(snapshot["data"]["event_name"], "object.updated")
                    self.assertEqual(snapshot["data"]["update_fields"], ["status", "stripe_payment_intent_id", "updated_at"])
                    state = snapshot["data"]["object_state"]
                    self.assertEqual(state["stripe_payment_intent_id"], "pi_guard")
                    self.assertEqual(state["status"], DepositStatus.CHECKOUT_CREATED)
                    history = [json.loads(line) for line in writer.layout.history_path_for_instance(record).read_text().splitlines()]
                    self.assertEqual(history[-1]["data"]["object_state"], state)

    def test_rejected_stale_update_does_not_emit_an_object_update(self):
        for model in (DamageDeposit, ReservationPaymentHold):
            record = self.record(model)
            payment = self.payment(record)
            model.objects.filter(pk=record.pk).update(status=DepositStatus.CANCELED)
            with patch("bookings.signals._write_object_state") as write:
                payment.persist()
            write.assert_not_called()
            self.assertEqual(payment.record.status, DepositStatus.CANCELED)

    def test_snapshot_writer_failure_does_not_break_guarded_financial_persistence(self):
        for model in (DamageDeposit, ReservationPaymentHold):
            record = self.record(model)
            payment = self.payment(record)
            with patch("bookings.data_lake.DataLakeObjectStateWriter.from_settings", side_effect=OSError("Synthetic lake unavailable")):
                payment.persist()
            self.assertTrue(payment.successful)
            record.refresh_from_db()
            self.assertEqual(record.status, DepositStatus.REQUIRES_CAPTURE)
            self.assertEqual(record.stripe_payment_intent_id, "pi_guard")

    def record(self, model, **fields):
        return model.objects.create(
            guest_name="Synthetic guest", email="guard@example.invalid",
            status=DepositStatus.CHECKOUT_CREATED, stripe_checkout_session_id="cs_guard", **fields,
        )

    @staticmethod
    def payment(record, intent="pi_guard", status="requires_capture"):
        return PaymentAuthorization(record, SimpleNamespace(payment_intent=SimpleNamespace(id=intent, status=status)))

    def test_concurrent_terminal_transition_is_not_overwritten_or_misreported(self):
        for model in (DamageDeposit, ReservationPaymentHold):
            for terminal in (DepositStatus.CANCELED, DepositStatus.CAPTURED):
                with self.subTest(model=model, terminal=terminal):
                    record = self.record(model, stripe_payment_intent_id="pi_guard")
                    payment = self.payment(record)
                    model.objects.filter(pk=record.pk).update(status=terminal, notes="Concurrent terminal transition")
                    result = payment.persist()
                    self.assertEqual(result.status, terminal)
                    self.assertEqual(result.notes, "Concurrent terminal transition")
                    self.assertEqual(payment.successful, terminal == DepositStatus.CAPTURED)
                    with patch.object(BookingEmailService, "send_damage_deposit_confirmation") as damage_mail, patch.object(
                        BookingEmailService, "send_reservation_payment_confirmation",
                    ) as stay_mail:
                        payment.send_confirmation(BookingEmailService())
                    self.assertEqual(damage_mail.call_count + stay_mail.call_count, int(terminal == DepositStatus.CAPTURED))

    def test_concurrent_reference_session_or_provider_change_is_not_overwritten(self):
        changes = (
            {"stripe_payment_intent_id": "pi_other"},
            {"stripe_checkout_session_id": "cs_other"},
            {"payment_provider": DepositProvider.PAYPAL},
        )
        for model in (DamageDeposit, ReservationPaymentHold):
            for change in changes:
                with self.subTest(model=model, change=change):
                    record = self.record(model, stripe_payment_intent_id="pi_guard")
                    payment = self.payment(record)
                    model.objects.filter(pk=record.pk).update(**change)
                    payment.persist()
                    for field, value in change.items():
                        self.assertEqual(getattr(payment.record, field), value)
                    self.assertEqual(payment.record.status, DepositStatus.CHECKOUT_CREATED)
                    self.assertFalse(payment.successful)

    def test_mismatched_or_missing_incoming_intent_cannot_claim_authorization(self):
        for model in (DamageDeposit, ReservationPaymentHold):
            for incoming in ("pi_other", ""):
                with self.subTest(model=model, incoming=incoming):
                    record = self.record(model, stripe_payment_intent_id="pi_guard")
                    payment = self.payment(record, intent=incoming)
                    payment.persist()
                    self.assertEqual(payment.record.stripe_payment_intent_id, "pi_guard")
                    self.assertEqual(payment.record.status, DepositStatus.CHECKOUT_CREATED)
                    self.assertFalse(payment.successful)

    def test_matching_first_authorization_is_persisted(self):
        for model in (DamageDeposit, ReservationPaymentHold):
            record = self.record(model)
            payment = self.payment(record)
            payment.persist()
            self.assertTrue(payment.successful)
            self.assertEqual(payment.record.stripe_payment_intent_id, "pi_guard")
            self.assertEqual(payment.record.status, DepositStatus.REQUIRES_CAPTURE)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", DEPOSIT_AMOUNT_CENTS=20000,
    STRIPE_SECRET_KEY="sk_test_quote",
)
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

    def test_changed_deposit_requires_new_preview_and_preserves_issued_amount(self):
        from .finance_settings import DepositDefaultsForm
        site = SiteSettings.current()
        original = ReviewedQuoteService.review_key(self.inquiry, site)

        def change_default(amount):
            current = SiteSettings.current()
            form = DepositDefaultsForm({"amount": amount, "revision": current.updated_at.isoformat()})
            self.assertTrue(form.is_valid())
            self.assertTrue(form.save(self.staff, current))

        change_default("143.54")
        self.assertNotEqual(original, ReviewedQuoteService.review_key(self.inquiry, SiteSettings.current()))
        self.send_quote()
        change_default("321.45")
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.reviewed_quote["deposit_cents"], 14354)
        self.assertEqual(self.inquiry.deposit_cents, 14354)
        self.assert_no_payment()

    def test_calendar_rates_show_exact_stay_nights_without_repricing(self):
        first, checkout = self.inquiry.check_in, self.inquiry.check_out
        day = timedelta(days=1)
        combined = BookableItem.objects.create(slug="combined-calendar-context", name="Combined context")
        combined.physical_components.add(self.stay)
        for label, start, end, active, item in (
            ("Starts before arrival", first - day, first, True, self.stay),
            ("Overlapping override", first, checkout, True, self.stay),
            ("Ends after departure", checkout - day, checkout + day, True, self.stay),
            ("Checkout only", checkout, checkout, True, self.stay),
            ("Before arrival only", first - day, first - day, True, self.stay),
            ("Inactive override", first, checkout - day, False, self.stay),
            ("Other offer", first, checkout - day, True, combined),
        ):
            DailyPriceOverride.objects.create(
                item=item, start_date=start, end_date=end, nightly_price="137.00", is_active=active, label=label,
            )
        self.inquiry.subtotal_cents = 10000
        self.inquiry.save(update_fields=["subtotal_cents"])
        before = BookingInquiry.objects.values().get(pk=self.inquiry.pk)

        response = self.staff_client.get(self.staff_url)
        self.assertContains(response, "137.00 USD per night")
        self.assertContains(response, "Selected stay:")
        self.assertContains(response, "are not applied to the amount below")
        rates = response.context["calendar_rates"]
        self.assertEqual([(r["label"], r["first_night"], r["last_night"]) for r in rates], [
            ("Starts before arrival", first, first),
            ("Overlapping override", first, checkout - day),
            ("Ends after departure", checkout - day, checkout - day),
        ])
        self.assertEqual(response.context["form"]["stay_amount"].value(), 100)
        self.assertEqual(BookingInquiry.objects.values().get(pk=self.inquiry.pk), before)
        self.client.force_login(self.guest)
        self.assertNotEqual(self.client.get(self.staff_url).status_code, 200)
        self.assert_no_payment()

    def test_combined_rates_show_own_and_component_records_separately(self):
        second = BookableItem.objects.create(slug="second-calendar-context", name="Second component")
        combined = BookableItem.objects.create(slug="combined-rate-context", name="Combined product")
        combined.physical_components.add(self.stay, second)
        self.inquiry.item = combined
        self.inquiry.save(update_fields=["item"])
        preview = self.staff_client.get(self.staff_url)
        self.assertContains(preview, "No active calendar rate overrides for these nights.")
        for item in (combined, self.stay, second):
            DailyPriceOverride.objects.create(
                item=item, start_date=self.inquiry.check_in, end_date=self.inquiry.check_in,
                label=item.slug, nightly_price="200.00",
            )
        response = self.staff_client.get(self.staff_url)
        self.assertContains(response, "Selected stay:", count=1)
        self.assertContains(response, "Component unit:", count=2)
        self.assertEqual(
            {r["label"]: r["is_selected_product"] for r in response.context["calendar_rates"]},
            {combined.slug: True, self.stay.slug: False, second.slug: False},
        )

    def test_rate_changes_do_not_touch_issued_quote_or_guest_page(self):
        inquiry = issue_fixture_quote(self.inquiry)
        before = BookingInquiry.objects.values().get(pk=inquiry.pk)
        rate = DailyPriceOverride.objects.create(
            item=self.stay, start_date=inquiry.check_in, end_date=inquiry.check_in,
            label="Internal rate label", nightly_price="137.00",
        )
        self.assertContains(self.staff_client.get(self.staff_url), "137.00 USD per night")
        rate.nightly_price = "169.00"
        rate.save(update_fields=["nightly_price"])
        self.assertContains(self.staff_client.get(self.staff_url), "169.00 USD per night")
        guest = open_fixture_quote(self.client, inquiry)
        self.assertContains(guest, "178.25 USD")
        self.assertNotContains(guest, "Internal rate label")
        self.assertNotContains(guest, "Calendar rates")
        self.assertEqual(BookingInquiry.objects.values().get(pk=inquiry.pk), before)
        self.assert_no_payment()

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
        email_redirect = self.client.get(urlsplit(link).path)
        self.assertEqual(email_redirect.headers["Referrer-Policy"], "no-referrer")
        guest_quote = self.client.get(email_redirect["Location"])
        self.assertContains(guest_quote, "178.25 USD")
        self.assertContains(guest_quote, "200.00 USD")
        self.assertContains(guest_quote, "378.25 USD")
        self.assertContains(guest_quote, "Includes all required stay fees.")
        self.assertContains(guest_quote, "The inquiry and quote do not charge or authorize your card.")
        self.assertEqual(guest_quote.headers["Referrer-Policy"], "same-origin")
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

    def create_checkout(self, inquiry, *, session_id="cs_test_lifecycle"):
        open_fixture_quote(self.client, inquiry)
        with patch("bookings.services.stripe.Customer.create", return_value=SimpleNamespace(id="cus_test_lifecycle")), patch(
            "bookings.services.stripe.checkout.Session.create",
            return_value=SimpleNamespace(id=session_id, url="https://checkout.stripe.test/lifecycle"),
        ) as create:
            response = self.client.post(self.checkout_url, self.checkout_data(inquiry), HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 201)
        return create.call_args.kwargs["metadata"]

    def test_old_checkout_link_does_not_reopen_stored_provider_url(self):
        inquiry = issue_fixture_quote(self.inquiry)
        self.create_checkout(inquiry)
        retry = reverse("bookings:combined-payment-checkout", args=[inquiry.payment_confirmation_token])
        self.assertRedirects(self.client.get(retry), self.quote_url, fetch_redirect_response=False)
        for status in (BookingStatus.CANCELED, BookingStatus.DECLINED):
            BookingInquiry.objects.filter(pk=inquiry.pk).update(status=status)
            with self.subTest(status=status):
                self.assertNotIn("checkout.stripe.test", self.client.get(retry)["Location"])
                self.assertNotEqual(self.client.get(retry)["Location"], self.quote_url)

    def test_expired_checkout_restarts_and_preserves_old_payment_records(self):
        inquiry = issue_fixture_quote(self.inquiry)
        self.create_checkout(inquiry)
        with patch(
            "bookings.services.stripe.checkout.Session.retrieve", return_value=SimpleNamespace(status="expired"),
        ):
            self.create_checkout(inquiry, session_id="cs_test_lifecycle_replacement")
        for records in (inquiry.damage_deposits, inquiry.payment_holds):
            self.assertEqual(records.get(stripe_checkout_session_id="cs_test_lifecycle").status, DepositStatus.CANCELED)
            self.assertEqual(
                records.get(stripe_checkout_session_id="cs_test_lifecycle_replacement").status, DepositStatus.CHECKOUT_CREATED,
            )

    def test_safe_staff_requote_rejects_open_session_and_accepts_expired_one(self):
        inquiry = issue_fixture_quote(self.inquiry)
        self.create_checkout(inquiry)
        with patch("bookings.services.stripe.checkout.Session.retrieve", return_value=SimpleNamespace(status="open")):
            result = self.send_quote()
        self.assertContains(result, "still active or needs reconciliation", status_code=422)
        with patch("bookings.services.stripe.checkout.Session.retrieve", return_value=SimpleNamespace(status="expired")):
            self.assertContains(self.send_quote(), "Reviewed quote sent to the guest.")
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.payment_holds.get().status, DepositStatus.CANCELED)
        self.assertEqual(self.client.get(self.quote_url).status_code, 404)

    def test_interrupted_checkout_reuses_same_idempotency_key_and_open_session(self):
        inquiry = issue_fixture_quote(self.inquiry)
        open_fixture_quote(self.client, inquiry)
        data = self.checkout_data(inquiry)
        session = SimpleNamespace(id="cs_test_retry", status="open", url="https://checkout.stripe.test/retry")
        with patch("bookings.services.stripe.Customer.create", return_value=SimpleNamespace(id="cus_test_retry")), patch(
            "bookings.services.stripe.checkout.Session.create",
            side_effect=[stripe.APIConnectionError("fixture interruption"), session],
        ) as create, patch("bookings.services.stripe.checkout.Session.retrieve", return_value=session):
            for code in (400, 201, 201):
                self.assertEqual(self.client.post(self.checkout_url, data, HTTP_ACCEPT="application/json").status_code, code)
        self.assertEqual(create.call_count, 2)
        requests = [call.kwargs for call in create.call_args_list]
        self.assertEqual(requests[0], requests[1])
        self.assertEqual(inquiry.damage_deposits.count(), 1)
        self.assertEqual(inquiry.payment_holds.count(), 1)

    def test_uncertain_or_completed_session_does_not_create_a_replacement(self):
        inquiry = issue_fixture_quote(self.inquiry)
        self.create_checkout(inquiry)
        with patch("bookings.services.stripe.checkout.Session.retrieve", side_effect=[
            stripe.APIConnectionError("fixture provider unavailable"), SimpleNamespace(status="complete"),
        ]), patch("bookings.services.stripe.checkout.Session.create") as create:
            for _ in range(2):
                response = self.client.post(self.checkout_url, self.checkout_data(inquiry), HTTP_ACCEPT="application/json")
                self.assertEqual(response.status_code, 400)
        create.assert_not_called()
        self.assertEqual(inquiry.payment_holds.count(), 1)
        self.assertEqual(inquiry.damage_deposits.count(), 1)

    def combined_fixture(self, inquiry):
        metadata = self.create_checkout(inquiry)
        session = SimpleNamespace(status="complete", setup_intent="seti_fixture", metadata=metadata)
        setup = SimpleNamespace(
            id="seti_fixture", status="succeeded", payment_method="pm_fixture", customer="cus_fixture", metadata=metadata,
        )
        return session, setup

    def test_final_authorization_checks_inventory_for_callback_and_webhook(self):
        inquiry = issue_fixture_quote(self.inquiry)
        session, setup = self.combined_fixture(inquiry)
        BookingInquiry.objects.create(
            item=inquiry.item, check_in=inquiry.check_in, check_out=inquiry.check_out, guest_name="Other fixture",
            email="other@example.com", status=BookingStatus.CONFIRMED,
        )
        event = {"type": "checkout.session.completed", "data": {"object": {
            "id": "cs_test_lifecycle", "mode": "setup", "setup_intent": setup.id,
        }}}
        with patch("bookings.services.stripe.checkout.Session.retrieve", return_value=session), patch(
            "bookings.services.stripe.SetupIntent.retrieve", return_value=setup,
        ), patch("bookings.services.stripe.PaymentIntent.create") as create:
            self.assertIsNone(DamageDepositService().handle_event(event))
            self.assertIsNone(ReservationPaymentHoldService().handle_event(event))
            self.assertIsNone(DamageDepositService().sync_checkout_session("cs_test_lifecycle"))
            self.assertIsNone(ReservationPaymentHoldService().sync_checkout_session("cs_test_lifecycle"))
            self.assertEqual(
                ReservationPaymentHoldService().finalize_combined_checkout_session("cs_test_lifecycle"), (None, None),
            )
        create.assert_not_called()
        self.assertEqual(inquiry.damage_deposits.get().status, DepositStatus.CHECKOUT_CREATED)
        self.assertEqual(inquiry.payment_holds.get().status, DepositStatus.CHECKOUT_CREATED)

    def test_final_authorization_rechecks_terms_and_cancellation(self):
        inquiry = issue_fixture_quote(self.inquiry)
        session, setup = self.combined_fixture(inquiry)
        site = SiteSettings.current()
        original = site.damage_terms_body
        site.damage_terms_body += " Revised fixture terms."
        site.save(update_fields=["damage_terms_body"])
        with patch("bookings.services.stripe.checkout.Session.retrieve", return_value=session), patch(
            "bookings.services.stripe.SetupIntent.retrieve", return_value=setup,
        ), patch("bookings.services.stripe.PaymentIntent.create") as create:
            service = ReservationPaymentHoldService()
            self.assertEqual(service.finalize_combined_checkout_session("cs_test_lifecycle"), (None, None))
            site.damage_terms_body = original
            site.save(update_fields=["damage_terms_body"])
            inquiry.cancel()
            self.assertEqual(service.finalize_combined_checkout_session("cs_test_lifecycle"), (None, None))
        create.assert_not_called()

    def test_partial_authorization_resumes_without_duplicate_payment(self):
        inquiry = issue_fixture_quote(self.inquiry)
        session, setup = self.combined_fixture(inquiry)
        with patch("bookings.services.stripe.checkout.Session.retrieve", return_value=session), patch(
            "bookings.services.stripe.SetupIntent.retrieve", return_value=setup,
        ), patch("bookings.services.stripe.PaymentIntent.create", side_effect=[
            SimpleNamespace(id="pi_test_deposit", status="requires_capture"),
            stripe.APIConnectionError("fixture interruption"),
            SimpleNamespace(id="pi_test_stay", status="requires_capture"),
        ]) as create:
            service = ReservationPaymentHoldService()
            with self.assertRaises(stripe.APIConnectionError):
                service.finalize_combined_checkout_session("cs_test_lifecycle")
            self.assertEqual(inquiry.damage_deposits.get().status, DepositStatus.REQUIRES_CAPTURE)
            deposit, hold = service.finalize_combined_setup_intent(setup.id)
            self.assertEqual(deposit.stripe_payment_intent_id, "pi_test_deposit")
            self.assertEqual(hold.stripe_payment_intent_id, "pi_test_stay")
            service.finalize_combined_checkout_session("cs_test_lifecycle")
        self.assertEqual(create.call_count, 3)
        self.assertEqual(create.call_args_list[1].kwargs["idempotency_key"], create.call_args_list[2].kwargs["idempotency_key"])

    @override_settings(BOOKING_INQUIRY_RECIPIENTS=["business@example.invalid"])
    def test_successful_combined_retry_retries_unsent_mail_without_provider_calls(self):
        inquiry = issue_fixture_quote(self.inquiry)
        session, setup = self.combined_fixture(inquiry)
        service = ReservationPaymentHoldService()
        with patch("bookings.services.stripe.checkout.Session.retrieve", return_value=session), patch(
            "bookings.services.stripe.SetupIntent.retrieve", return_value=setup,
        ), patch("bookings.services.stripe.PaymentIntent.create", side_effect=[
            SimpleNamespace(id="pi_test_deposit", status="requires_capture"),
            SimpleNamespace(id="pi_test_stay", status="requires_capture"),
        ]), patch("bookings.services.send_mail", side_effect=RuntimeError("Synthetic SMTP outage")):
            deposit, hold = service.finalize_combined_checkout_session("cs_test_lifecycle")
        self.assertNotIn(BookingEmailService.DAMAGE_DEPOSIT_EMAIL_MARKER, deposit.notes)
        self.assertNotIn(BookingEmailService.RESERVATION_PAYMENT_EMAIL_MARKER, hold.notes)
        with patch("bookings.services.stripe.checkout.Session.retrieve") as checkout, patch(
            "bookings.services.stripe.SetupIntent.retrieve",
        ) as setup_read, patch("bookings.services.stripe.PaymentIntent.create") as create:
            service.finalize_combined_checkout_session("cs_test_lifecycle")
            self.assertEqual(len(mail.outbox), 4)
            self.assertEqual([message.to for message in mail.outbox], [
                ["business@example.invalid"], [inquiry.email],
                ["business@example.invalid"], [inquiry.email],
            ])
            service.finalize_combined_checkout_session("cs_test_lifecycle")
            self.assertEqual(len(mail.outbox), 4)
        checkout.assert_not_called()
        setup_read.assert_not_called()
        create.assert_not_called()

    @override_settings(BOOKING_INQUIRY_RECIPIENTS=["business@example.invalid"])
    def test_successful_setup_retry_preserves_sent_marker_and_retries_only_unsent_hold(self):
        inquiry = issue_fixture_quote(self.inquiry)
        _, setup = self.combined_fixture(inquiry)
        deposit = inquiry.damage_deposits.get()
        hold = inquiry.payment_holds.get()
        for record, reference in ((deposit, "pi_test_deposit"), (hold, "pi_test_stay")):
            record.status = DepositStatus.REQUIRES_CAPTURE
            record.stripe_payment_intent_id = reference
            record.save(update_fields=["status", "stripe_payment_intent_id"])
        BookingEmailService().send_damage_deposit_confirmation(deposit)
        mail.outbox.clear()
        with patch("bookings.services.stripe.SetupIntent.retrieve", return_value=setup), patch(
            "bookings.services.stripe.PaymentIntent.create",
        ) as create:
            ReservationPaymentHoldService().finalize_combined_setup_intent(setup.id)
            self.assertEqual(len(mail.outbox), 2)
            self.assertIn("Reservation payment", mail.outbox[0].subject)
            ReservationPaymentHoldService().finalize_combined_setup_intent(setup.id)
            self.assertEqual(len(mail.outbox), 2)
        create.assert_not_called()

    def test_pending_deposit_is_not_treated_as_authorized(self):
        inquiry = issue_fixture_quote(self.inquiry)
        session, setup = self.combined_fixture(inquiry)
        with patch("bookings.services.stripe.checkout.Session.retrieve", return_value=session), patch(
            "bookings.services.stripe.SetupIntent.retrieve", return_value=setup,
        ), patch("bookings.services.stripe.PaymentIntent.create", return_value=SimpleNamespace(
            id="pi_test_pending", status="processing",
        )) as create:
            with self.assertRaises(stripe.StripeError):
                ReservationPaymentHoldService().finalize_combined_checkout_session("cs_test_lifecycle")
        self.assertEqual(create.call_count, 1)
        self.assertEqual(inquiry.damage_deposits.get().status, DepositStatus.CHECKOUT_CREATED)
        self.assertEqual(inquiry.payment_holds.get().stripe_payment_intent_id, "")

    def test_pending_intents_do_not_trigger_scheduled_capture_or_release(self):
        hold = ReservationPaymentHold.objects.create(
            inquiry=self.inquiry, guest_name=self.inquiry.guest_name, email=self.inquiry.email,
            stripe_payment_intent_id="pi_test_pending_stay", status=DepositStatus.REQUIRES_CAPTURE,
            capture_after=timezone.now() - timedelta(minutes=1),
        )
        ended = BookingInquiry.objects.create(
            guest_name="Ended fixture", email="ended@example.com",
            check_in=timezone.localdate() - timedelta(days=3), check_out=timezone.localdate() - timedelta(days=1),
        )
        deposit = DamageDeposit.objects.create(
            inquiry=ended, guest_name=ended.guest_name, email=ended.email,
            stripe_payment_intent_id="pi_test_pending_deposit", status=DepositStatus.REQUIRES_CAPTURE,
        )
        for provider_status in ("processing", "requires_confirmation"):
            with patch("bookings.services.stripe.PaymentIntent.retrieve", return_value={"status": provider_status}), patch(
                "bookings.services.stripe.PaymentIntent.capture",
            ) as capture, patch("bookings.services.stripe.PaymentIntent.cancel") as cancel:
                self.assertEqual(ReservationPaymentHoldService().process_lifecycle()["captured"], 0)
                self.assertEqual(DamageDepositService().process_lifecycle()["released"], 0)
            capture.assert_not_called()
            cancel.assert_not_called()
            hold.refresh_from_db()
            deposit.refresh_from_db()
            self.assertEqual(hold.status, DepositStatus.CHECKOUT_CREATED)
            self.assertEqual(deposit.status, DepositStatus.CHECKOUT_CREATED)

    def test_pending_historical_checkout_return_and_event_do_not_claim_authorization(self):
        for model, service, success in (
            (DamageDeposit, DamageDepositService, "deposit-success"),
            (ReservationPaymentHold, ReservationPaymentHoldService, "reservation-payment-success"),
        ):
            with self.subTest(model=model):
                record = model.objects.create(
                    inquiry=self.inquiry, guest_name=self.inquiry.guest_name, email=self.inquiry.email,
                    stripe_checkout_session_id="cs_test_historical", status=DepositStatus.CHECKOUT_CREATED,
                )
                session = SimpleNamespace(
                    id="cs_test_historical", mode="payment", status="complete", payment_intent="pi_test_historical",
                )
                event = {"type": "checkout.session.completed", "data": {"object": vars(session)}}
                with patch("bookings.services.stripe.checkout.Session.retrieve", return_value=session), patch(
                    "bookings.services.stripe.PaymentIntent.retrieve", return_value={"status": "processing"},
                ):
                    service().handle_event(event)
                    result = self.client.get(reverse("bookings:" + success), {"session_id": session.id})
                self.assertEqual(result.status_code, 302)
                self.assertNotIn("payment-confirmation", result["Location"])
                record.refresh_from_db()
                self.assertEqual(record.status, DepositStatus.CHECKOUT_CREATED)
                self.assertEqual(record.stripe_payment_intent_id, "pi_test_historical")
                self.assertEqual(len(mail.outbox), 0)
                record.delete()
