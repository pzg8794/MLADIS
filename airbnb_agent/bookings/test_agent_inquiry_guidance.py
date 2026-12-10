from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .agent_inquiry_guidance import AgentInquiryGuidance
from .models import (
    AgentConversation, AgentFAQ, BookableItem, BookingCategory, DamageDeposit,
    HouseRule, ReservationPaymentHold,
)
from .provider_test_fixtures import completed_openai_response
from .services import AgentRequest, BookingAgentService


@override_settings(OPENAI_API_KEY="")
class AgentInquiryGuidanceTests(TestCase):
    EN = "Does submitting an initial inquiry charge my card or authorize a payment?"
    ES = "¿Me cobran o autorizan un pago al enviar una solicitud de reserva?"

    def ask(self, message, **kwargs):
        return AgentRequest(message=message, session_id="policy-fixture", **kwargs)

    def check_policy(self, text, *, spanish=False):
        self.assertIn(AgentInquiryGuidance.NO_PAYMENT_ES if spanish else AgentInquiryGuidance.NO_PAYMENT, text)
        self.assertIn(AgentInquiryGuidance.FOLLOW_UP_ES if spanish else AgentInquiryGuidance.FOLLOW_UP, text)
        for stale in ("$200", "Stripe", "PayPal", "complete the secure deposit"):
            self.assertNotIn(stale, text)

    def test_initial_inquiry_faq_projection_answers_both_languages(self):
        with patch("bookings.services._build_openai_client") as build:
            for message, spanish in ((self.EN, False), (self.ES, True)):
                with self.subTest(spanish=spanish):
                    response = BookingAgentService(api_key="fixture-key").reply(self.ask(message))
                    self.check_policy(response.reply, spanish=spanish)
                    row = AgentConversation.objects.get(pk=response.conversation_id)
                    self.assertEqual(row.last_agent_reply, response.reply)
                    self.assertEqual(row.metadata["agent_mode"], "faq")
                    self.assertIn(row.metadata["faq_category"], ("deposit", "payment"))
        build.assert_not_called()

    def test_seeded_payment_deposit_and_booking_faq_answers_are_projected_not_rewritten(self):
        for question in ("How does the damage deposit work?", "Do you accept Stripe or PayPal?", "How do I book a stay?"):
            with self.subTest(question=question):
                faq = AgentFAQ.objects.get(question=question)
                old_answer = faq.answer
                response = BookingAgentService().reply(self.ask(question))
                self.check_policy(response.reply)
                row = AgentConversation.objects.get(pk=response.conversation_id)
                self.assertEqual(row.metadata["faq_id"], faq.pk)
                faq.refresh_from_db()
                self.assertEqual(faq.answer, old_answer)

    def test_independent_later_payment_and_property_faq_are_not_reclassified(self):
        self.assertFalse(AgentInquiryGuidance.is_inquiry_payment_question("Can I send the payment after you confirm the quote?"))
        faq = AgentFAQ.objects.get(question="Are parties allowed?")
        result = BookingAgentService().reply(self.ask(faq.question))
        self.assertEqual(result.reply, faq.answer)
        self.assertEqual(AgentConversation.objects.get(pk=result.conversation_id).metadata["faq_id"], faq.pk)

    @patch("bookings.agent_faq.LocalAgentFAQService.match", return_value=None)
    def test_setup_and_provider_fallback_explain_the_inquiry_policy(self, _faq_match):
        create = Mock(side_effect=RuntimeError("Fixture provider failure"))
        fake = SimpleNamespace(responses=SimpleNamespace(create=create))
        for message, spanish in ((self.EN, False), (self.ES, True)):
            for mode, key in (("setup", ""), ("fallback", "fixture-key")):
                with self.subTest(mode=mode, spanish=spanish):
                    result = BookingAgentService(api_key=key, client=fake).reply(self.ask(message))
                    self.check_policy(result.reply, spanish=spanish)
                    self.assertEqual(AgentConversation.objects.get(pk=result.conversation_id).metadata["agent_mode"], mode)
        self.assertEqual(create.call_count, 2)

    def test_prompt_prefers_current_policy_and_retains_non_payment_context(self):
        legacy = "After submitting the booking form, complete the $200 authorization hold through Stripe."
        stay = BookableItem.objects.create(
            name="Fixture stay", category=BookingCategory.STAY, slug="fixture-stay-guidance",
            short_description=legacy, description="Kitchen and dining area.",
        )
        HouseRule.objects.create(item=stay, title="Quiet hours", description="Keep noise down after 10 PM.")
        AgentConversation.objects.create(
            item=stay, session_id="policy-fixture", last_user_message="Is the kitchen available?",
            last_agent_reply=legacy + "\nUse the kitchen during your stay.",
        )
        create = Mock(return_value=completed_openai_response(AgentInquiryGuidance.policy()))
        fake = SimpleNamespace(responses=SimpleNamespace(create=create))
        with (
            patch("bookings.agent_faq.LocalAgentFAQService.match", return_value=None),
            patch("bookings.services._repo_knowledge_snippets", return_value=(legacy, "Concierge transport by request.")),
            patch("bookings.services._agent_knowledge_source_snippets", return_value=(legacy, "Wi-Fi is available.")),
        ):
            result = BookingAgentService(api_key="fixture-key", client=fake).reply(self.ask(self.EN, item_id=stay.pk))
        self.check_policy(result.reply)
        instructions = create.call_args.kwargs["instructions"]
        self.assertIn("authoritative inquiry policy", instructions)
        self.assertIn(AgentInquiryGuidance.NO_PAYMENT, instructions)
        context = create.call_args.kwargs["input"]
        self.assertIn(AgentInquiryGuidance.NO_PAYMENT, context)
        self.assertNotIn(legacy, context)
        for fact in ("Quiet hours: Keep noise down after 10 PM.", "Kitchen and dining area.", "Concierge transport by request.", "Wi-Fi is available.", "Use the kitchen during your stay."):
            self.assertIn(fact, context)

    def test_stock_repository_guidance_does_not_send_legacy_checkout_copy(self):
        context = BookingAgentService()._repo_knowledge_context()
        for stale in ("secure damage-deposit hold", "secure deposit hold", "authorization hold through Stripe Checkout or PayPal"):
            self.assertNotIn(stale, context)
        self.assertIn("MLADIS does not store full card numbers", context)

    def test_initial_inquiry_creates_no_payment_or_checkout(self):
        day = timezone.localdate() + timedelta(days=3)
        stay = BookableItem.objects.create(
            name="Fixture inquiry", category=BookingCategory.STAY,
            slug="fixture-inquiry", short_description="Local test stay.",
        )
        result = self.client.post(
            reverse("bookings:inquiry-create"),
            {
                "item": stay.pk, "guest_name": "Fixture guest", "email": "guest@example.test",
                "check_in": day, "check_out": day + timedelta(days=2), "guests": 2,
            },
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()["inquiry"]["quote_state"], "requested")
        self.assertNotIn("Location", result.headers)
        self.assertFalse(DamageDeposit.objects.exists())
        self.assertFalse(ReservationPaymentHold.objects.exists())
