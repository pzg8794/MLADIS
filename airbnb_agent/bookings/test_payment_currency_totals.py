from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BookingInquiry, DepositStatus, Invoice, InvoiceStatus, ReservationPaymentHold
from .ops_finance import PaymentsTransactionsService


class PaymentCurrencyTotalsTests(TestCase):
    def summary(self):
        return {card["label"]: card for card in PaymentsTransactionsService().summary_cards()}

    def invoice(self, status, currency, amount, inquiry=None):
        return Invoice.objects.create(
            inquiry=inquiry, recipient_name="Fixture Guest", recipient_email="finance@example.invalid",
            status=status, currency=currency, total_cents=amount,
        )

    def hold(self, status, currency, amount, inquiry=None):
        return ReservationPaymentHold.objects.create(
            inquiry=inquiry, guest_name="Fixture Guest", email="finance@example.invalid",
            status=status, currency=currency, amount_cents=amount,
        )

    def inquiry(self):
        day = timezone.localdate() + timedelta(days=5)
        return BookingInquiry.objects.create(
            guest_name="Fixture Guest", email="finance@example.invalid", check_in=day, check_out=day + timedelta(days=1),
        )

    def test_all_summary_cards_separate_currencies_and_preserve_source_precedence(self):
        paid, pending = self.inquiry(), self.inquiry()
        self.invoice(InvoiceStatus.PAID, "usd", 12000, paid)
        self.hold(DepositStatus.CAPTURED, "USD", 12000, paid)
        self.hold(DepositStatus.CAPTURED, "EUR", 5000)
        self.hold(DepositStatus.CAPTURED, "eur", 99)
        self.invoice(InvoiceStatus.SENT, "usd", 7500, pending)
        self.hold(DepositStatus.CHECKOUT_CREATED, "USD", 7500, pending)
        self.hold(DepositStatus.CHECKOUT_CREATED, "eur", 3450)
        self.hold(DepositStatus.CANCELED, "eur", 2000)
        self.hold(DepositStatus.CANCELED, "usd", 3000)
        self.hold(DepositStatus.CANCELED, "usd", 12000, paid)
        self.hold(DepositStatus.REQUIRES_CAPTURE, "eur", 1255)
        self.hold(DepositStatus.REQUIRES_CAPTURE, "usd", 8300, pending)

        cards = self.summary()
        self.assertEqual(cards["Direct collections"]["value"], "50.99 EUR, 120.00 USD")
        self.assertEqual(cards["Pending Payments"]["value"], "34.50 EUR, 75.00 USD")
        self.assertEqual(cards["Released Holds"]["value"], "20.00 EUR, 30.00 USD")
        self.assertEqual(cards["Authorized Holds"]["value"], "12.55 EUR, 83.00 USD")
        self.assertEqual(cards["Direct collections"]["trend"], "3 completed records")

    def test_single_currency_zero_and_empty_are_distinct(self):
        self.hold(DepositStatus.REQUIRES_CAPTURE, "usd", 0)

        cards = self.summary()
        self.assertEqual(cards["Authorized Holds"]["value"], "0.00 USD")
        self.assertEqual(cards["Released Holds"]["value"], "No records")

    def test_empty_direct_balance_uses_filtered_currencies_without_counting_holds(self):
        self.assertEqual(self.summary()["Direct collections"]["value"], "No records")
        self.hold(DepositStatus.REQUIRES_CAPTURE, "eur", 1500)
        self.hold(DepositStatus.CANCELED, "USD", 1900)
        self.invoice(InvoiceStatus.SENT, "usd", 1000)
        direct = self.summary()["Direct collections"]
        self.assertEqual(direct["value"], "0.00 EUR, 0.00 USD")
        self.assertEqual(direct["trend"], "0 completed direct payments")
        self.assertEqual(PaymentsTransactionsService().summary_cards([])[0]["value"], "No records")

    def test_unknown_pending_currency_is_not_a_verified_zero(self):
        self.invoice(InvoiceStatus.SENT, "XXX", 5000)
        self.assertEqual(self.summary()["Direct collections"]["value"], "Currency unresolved")

    def test_unresolved_currency_does_not_turn_into_a_dollar_total(self):
        self.invoice(InvoiceStatus.PAID, "", 4100)
        self.invoice(InvoiceStatus.PAID, "XXX", 7200)
        self.assertEqual(self.summary()["Direct collections"]["value"], "Currency unresolved")
        self.hold(DepositStatus.CAPTURED, "EUR", 1000)

        card = self.summary()["Direct collections"]
        self.assertEqual(card["value"], "10.00 EUR")
        self.assertEqual(card["trend"], "3 completed records; currency unresolved on 2")

    def test_staff_page_and_api_use_same_values(self):
        self.invoice(InvoiceStatus.PAID, "usd", 12000)
        self.hold(DepositStatus.CAPTURED, "eur", 5000)
        user = get_user_model().objects.create_user("finance-summary-staff", is_staff=True)
        self.client.force_login(user)

        page = self.client.get(reverse("bookings:ops-payments"))
        api = self.client.get(reverse("bookings:ops-payments-api"))
        self.assertEqual(page.context["summary_cards"], api.json()["summary_cards"])
        self.assertContains(page, "50.00 EUR, 120.00 USD")
        self.assertEqual(Invoice.objects.get().status, InvoiceStatus.PAID)
        self.assertEqual(ReservationPaymentHold.objects.get().status, DepositStatus.CAPTURED)
