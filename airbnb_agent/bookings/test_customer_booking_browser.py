import os
from pathlib import Path
import subprocess
from unittest import skipUnless
from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings

from .models import BookableItem, BookingCategory, BookingInquiry, BookingStatus, DamageDeposit, ReservationPaymentHold, SiteSettings
from .services import DepositCheckoutResult, ReservationPaymentHoldService
from .test_signin_contracts import TEST_STORAGES


@skipUnless(os.environ.get('MLADIS_CUSTOMER_BROWSER') == '1', 'Opt-in isolated customer browser QA')
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND='django.core.mail.backends.filebased.EmailBackend', DEPOSIT_AMOUNT_CENTS=20000)
class CustomerQuoteBrowserTests(StaticLiveServerTestCase):
    host = '127.0.0.1'

    def test_inquiry_staff_quote_guest_review_and_controlled_checkout_failure(self):
        output = Path(os.environ['QA_OUTPUT'])
        output.mkdir(parents=True, exist_ok=True)
        Site.objects.update_or_create(pk=1, defaults={'domain': self.live_server_url.split('//')[1], 'name': 'Synthetic QA'})
        BookableItem.objects.get_or_create(slug='mladis-santo-domingo-guest-home', defaults={
            'name': 'Synthetic G-101', 'category': BookingCategory.STAY, 'is_active': True,
            'max_guests': 7, 'starting_price': 100, 'short_description': 'Synthetic isolated browser fixture',
        })
        site = SiteSettings.current()
        for field, value in {'property_rules_title': 'Synthetic QA rules', 'property_rules_version': 'qa-v1',
                             'property_rules_body': 'Synthetic guest rules for isolated tests only.',
                             'damage_terms_title': 'Synthetic QA deposit terms', 'damage_terms_version': 'qa-v1',
                             'damage_terms_body': 'Synthetic refundable authorization terms for isolated tests only.'}.items():
            setattr(site, field, value)
        site.save()
        password = 'Z9!qR7-V2mL8-tK5p'
        manager = get_user_model().objects.create_user('journey-manager', password=password, is_staff=True)
        self.assertFalse(manager.is_superuser)
        for width in (1440, 834, 390):
            user = get_user_model().objects.create_user(f'journey-guest-{width}',
                email=f'journey-{width}@example.test', password=password)
            EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        root = Path(__file__).resolve().parents[2]
        with self.settings(EMAIL_FILE_PATH=str(output / 'emails')), patch.object(
            ReservationPaymentHoldService, 'create_combined_checkout_for_inquiry',
            return_value=DepositCheckoutResult(False, 'Synthetic provider unavailable; no payment attempted.'),
        ) as checkout:
            subprocess.run([
                os.environ.get('QA_NODE', '/opt/homebrew/bin/node'),
                str(root / 'frontend/tests/customer-booking.test.cjs'), str(output),
            ], env={**os.environ, 'QA_ORIGIN': self.live_server_url}, check=True, timeout=180)
        self.assertEqual(checkout.call_count, 3)
        for width in (1440, 834, 390):
            inquiry = BookingInquiry.objects.get(guest_name=f'Synthetic Journey {width}')
            self.assertEqual(inquiry.status, BookingStatus.QUOTED)
            self.assertEqual(inquiry.user.username, f'journey-guest-{width}')
            self.assertEqual(inquiry.guests, 2)
            self.assertEqual(inquiry.reviewed_quote['stay_cents'], 17825)
            self.assertTrue(inquiry.required_documents_accepted)
            self.assertNotIn('checkout_in_progress_until', inquiry.reviewed_quote)
        self.assertFalse(DamageDeposit.objects.exists())
        self.assertFalse(ReservationPaymentHold.objects.exists())
