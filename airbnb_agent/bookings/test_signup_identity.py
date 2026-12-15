from datetime import timedelta
import os
from pathlib import Path
import subprocess
from unittest import skipUnless
from unittest.mock import patch

from allauth.account.models import EmailAddress, EmailConfirmationHMAC
from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import AdminAccess, BookableItem, BookingInquiry, CustomerProfile, Invoice
from .services import CustomerAccountService, ReservationRequestService
from .views import ReservationPaymentContextAPIView
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class SignupIdentityTests(TestCase):
    email = 'synthetic-guest@example.test'
    password = 'Z9!qR7-V2mL8-tK5p'

    def signup(self, email=None, **extra):
        return self.client.post(reverse('bookings:signup'), {
            'username': 'synthetic-new-customer', 'email': email or self.email,
            'password1': self.password, 'password2': self.password, **extra,
        })

    def historical_request(self, user=None):
        profile = CustomerProfile.objects.create(email=self.email, name='Synthetic Guest', user=user)
        return BookingInquiry.objects.create(
            item=BookableItem.objects.get(slug='mladis-santo-domingo-guest-home'),
            customer_profile=profile, user=user, guest_name=profile.name, email=self.email,
            check_in=timezone.localdate() + timedelta(days=30),
            check_out=timezone.localdate() + timedelta(days=32), guests=2,
        )

    def confirm_email(self, user):
        address = EmailAddress.objects.get(user=user, email=user.email)
        return self.client.post(reverse('account_confirm_email', kwargs={'key': EmailConfirmationHMAC(address).key}))

    def test_signup_does_not_promote_unverified_privileged_email(self):
        AdminAccess.objects.create(email=self.email, name='Synthetic reserved identity',
                                   grant_staff_access=True, grant_superuser_access=True)
        self.assertEqual(self.signup().status_code, 302)
        user = get_user_model().objects.get(username='synthetic-new-customer')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        response = self.client.get('/ops/admin/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])

    def test_unverified_account_cannot_claim_or_view_historical_request(self):
        inquiry = self.historical_request()
        self.assertEqual(self.signup().status_code, 302)
        inquiry.refresh_from_db()
        self.assertIsNone(inquiry.user_id)
        self.assertIsNone(inquiry.customer_profile.user_id)
        payload = self.client.get(reverse('bookings:account-summary-api')).json()
        self.assertEqual(payload['reservations'], [])
        self.assertFalse(payload['profile']['email_verified'])
        self.assertEqual(self.client.get(reverse('bookings:reservation-detail', args=[inquiry.pk])).status_code, 404)

    def test_confirmation_proves_ownership_before_linking_history(self):
        inquiry = self.historical_request()
        self.assertEqual(self.signup().status_code, 302)
        user = get_user_model().objects.get(username='synthetic-new-customer')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.email])
        self.assertIn('/oauth/confirm-email/', mail.outbox[0].body)
        self.assertEqual(self.confirm_email(user).status_code, 302)
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.user_id, user.pk)
        self.assertEqual(inquiry.customer_profile.user_id, user.pk)
        self.assertEqual(CustomerProfile.objects.filter(email=self.email).count(), 1)
        self.assertEqual(self.client.get(reverse('bookings:reservation-detail', args=[inquiry.pk])).status_code, 200)

    def test_confirmation_can_activate_preconfigured_privilege(self):
        AdminAccess.objects.create(email=self.email, name='Synthetic reserved identity',
                                   grant_staff_access=True, grant_superuser_access=True)
        self.assertEqual(self.signup().status_code, 302)
        user = get_user_model().objects.get(username='synthetic-new-customer')
        self.assertFalse(user.is_staff)
        self.assertEqual(self.confirm_email(user).status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_case_insensitive_duplicate_email_signup_is_rejected(self):
        owner = get_user_model().objects.create_user('existing-customer', email=self.email, password=self.password)
        inquiry = self.historical_request(owner)
        response = self.signup(self.email.upper())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Unable to create an account with this email')
        self.assertFalse(get_user_model().objects.filter(username='synthetic-new-customer').exists())
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.user_id, owner.pk)

    def test_verified_identity_cannot_reassign_another_users_record(self):
        owner = get_user_model().objects.create_user('record-owner', email='other@example.test')
        inquiry = self.historical_request(owner)
        user = get_user_model().objects.create_user('verified-customer', email=self.email)
        EmailAddress.objects.create(user=user, email=self.email, primary=True, verified=True)
        CustomerAccountService().link_user(user)
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.user_id, owner.pk)
        self.assertFalse(CustomerAccountService().reservations_for(user).filter(pk=inquiry.pk).exists())

    def test_unverified_user_can_manage_their_own_new_request(self):
        self.assertEqual(self.signup().status_code, 302)
        user = get_user_model().objects.get(username='synthetic-new-customer')
        inquiry = BookingInquiry.objects.create(
            item=BookableItem.objects.get(slug='mladis-santo-domingo-guest-home'), user=user,
            guest_name='Synthetic Guest', email=self.email,
            check_in=timezone.localdate() + timedelta(days=30),
            check_out=timezone.localdate() + timedelta(days=32), guests=2,
        )
        self.assertEqual(self.client.get(reverse('bookings:reservation-detail', args=[inquiry.pk])).status_code, 200)

    def test_new_inquiry_cannot_claim_an_unverified_historical_profile(self):
        historical = self.historical_request()
        self.signup()
        user = get_user_model().objects.get(username='synthetic-new-customer')
        proposed = BookingInquiry(
            item=historical.item, user=user, guest_name='Synthetic Guest', email=self.email,
            check_in=historical.check_out + timedelta(days=1),
            check_out=historical.check_out + timedelta(days=3), guests=2,
        )
        ReservationRequestService().prepare(proposed)
        proposed.save()
        historical.customer_profile.refresh_from_db()
        self.assertIsNone(historical.customer_profile.user_id)
        self.assertFalse(CustomerAccountService().reservations_for(user).filter(pk=historical.pk).exists())

    def test_payment_access_requires_verified_email_or_explicit_ownership(self):
        from django.test import RequestFactory

        historical = self.historical_request()
        self.signup()
        user = get_user_model().objects.get(username='synthetic-new-customer')
        request = RequestFactory().get('/api/booking/payment-context/')
        request.user, request.session = user, {}
        self.assertFalse(ReservationPaymentContextAPIView._can_access(request, historical))
        self.confirm_email(user)
        self.assertTrue(ReservationPaymentContextAPIView._can_access(request, historical))

    def test_signup_cannot_reserve_a_future_guests_profile_or_invoice(self):
        self.signup()
        user = get_user_model().objects.get(username='synthetic-new-customer')
        self.assertFalse(CustomerProfile.objects.filter(user=user).exists())
        later = BookingInquiry(
            item=BookableItem.objects.get(slug='mladis-santo-domingo-guest-home'),
            guest_name='Synthetic later guest', email=self.email,
            check_in=timezone.localdate() + timedelta(days=60),
            check_out=timezone.localdate() + timedelta(days=62), guests=2,
        )
        ReservationRequestService().prepare(later)
        later.save()
        invoice = Invoice.objects.create(inquiry=later, customer_profile=later.customer_profile,
                                         recipient_name=later.guest_name, recipient_email=self.email)
        self.assertIsNone(later.customer_profile.user_id)
        self.assertFalse(CustomerAccountService().invoices_for(user).filter(pk=invoice.pk).exists())

    def test_verified_fallback_respects_a_different_profile_owner(self):
        owner = get_user_model().objects.create_user('profile-owner', email='other@example.test')
        inquiry = self.historical_request(owner)
        inquiry.user = None
        inquiry.save(update_fields=['user'])
        claimant = get_user_model().objects.create_user('verified-claimant', email=self.email)
        EmailAddress.objects.create(user=claimant, email=self.email, primary=True, verified=True)
        self.assertFalse(CustomerAccountService().reservations_for(claimant).filter(pk=inquiry.pk).exists())
        CustomerAccountService().link_user(claimant)
        inquiry.refresh_from_db()
        self.assertIsNone(inquiry.user_id)
        self.assertEqual(inquiry.customer_profile.user_id, owner.pk)

    def test_email_failure_does_not_lose_created_account(self):
        with patch.object(EmailAddress, 'send_confirmation', side_effect=RuntimeError('synthetic SMTP unavailable')):
            self.assertEqual(self.signup().status_code, 302)
        user = get_user_model().objects.get(username='synthetic-new-customer')
        self.assertFalse(EmailAddress.objects.get(user=user).verified)
        self.assertEqual(self.client.get(reverse('bookings:dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('account_email')).status_code, 200)

    def test_csrf_is_required_for_signup(self):
        protected = Client(enforce_csrf_checks=True)
        self.assertEqual(protected.post(reverse('bookings:signup'), {}).status_code, 403)


@skipUnless(os.environ.get('MLADIS_CUSTOMER_BROWSER') == '1', 'Opt-in isolated customer browser QA')
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND='django.core.mail.backends.filebased.EmailBackend')
class SignupBrowserTests(StaticLiveServerTestCase):
    host = '127.0.0.1'

    def test_customer_signup_confirmation_and_signin(self):
        output = Path(os.environ['QA_OUTPUT'])
        output.mkdir(parents=True, exist_ok=True)
        Site.objects.update_or_create(pk=1, defaults={'domain': self.live_server_url.split('//')[1], 'name': 'Synthetic QA'})
        root = Path(__file__).resolve().parents[2]
        with self.settings(EMAIL_FILE_PATH=str(output / 'emails')):
            subprocess.run([
                os.environ.get('QA_NODE', '/opt/homebrew/bin/node'),
                str(root / 'frontend/tests/customer-signup.test.cjs'), str(output),
            ], env={**os.environ, 'QA_ORIGIN': self.live_server_url}, check=True, timeout=180)
        for width in (1440, 834, 390):
            user = get_user_model().objects.get(username=f'synthetic-customer-{width}')
            self.assertTrue(EmailAddress.objects.get(user=user).verified)
            self.assertFalse(user.is_staff)
        self.assertFalse(BookingInquiry.objects.exists())
