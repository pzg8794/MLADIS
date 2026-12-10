from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .agent_faq import LocalAgentFAQService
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

    def test_initial_inquiry_has_an_explicit_policy_reply_not_a_fabricated_faq_hit(self):
        with patch("bookings.services._build_openai_client") as build:
            for message, spanish in (
                (self.EN, False), (self.ES, True),
                ("Will I be charged for sending a booking request?", False),
                ("¿Se paga el depósito al enviar el formulario?", True),
            ):
                with self.subTest(spanish=spanish):
                    response = BookingAgentService(api_key="fixture-key").reply(self.ask(message))
                    self.check_policy(response.reply, spanish=spanish)
                    row = AgentConversation.objects.get(pk=response.conversation_id)
                    self.assertEqual(row.last_agent_reply, response.reply)
                    self.assertEqual(row.metadata["agent_mode"], "policy")
                    self.assertNotIn("faq_id", row.metadata)
                    self.assertNotIn("openai_response_id", row.metadata)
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

    def test_booking_faq_preserves_booking_steps_and_adds_payment_boundary(self):
        for question, spanish, details in (
            ("How do I book a stay?", False, ("stay", "dates", "guest count", "name", "email", "phone", "coupon")),
            ("How do I book a stay? Hola.", True, ("alojamiento", "fechas", "huéspedes", "nombre", "correo", "teléfono", "cupón")),
        ):
            with self.subTest(spanish=spanish):
                reply = BookingAgentService().reply(self.ask(question)).reply
                self.check_policy(reply, spanish=spanish)
                for detail in details:
                    self.assertIn(detail, reply)

    def test_faq_confidence_threshold_is_not_bypassed_for_payment_words(self):
        faq = AgentFAQ.objects.get(question="Do you accept Stripe or PayPal?")
        faq.min_score = 1
        faq.save(update_fields=["min_score"])
        service = LocalAgentFAQService()
        self.assertIsNone(service.match("payment penguin ocean violin orange astronomy"))
        self.assertIsNone(service.match(self.EN))
        self.assertIsNone(service.match(self.ES))
        self.assertEqual(service.match(faq.question).id, faq.pk)

    def test_later_refund_cancel_and_mixed_questions_are_not_policy_shortcuts(self):
        questions = (
            "Can I pay later after submitting the inquiry?",
            "I submitted an inquiry. How can I pay after you confirm the quote?",
            "Does the inquiry charge a card, and how do I cancel my reservation?",
            "Does the inquiry charge my card and what are the quiet hours?",
            "Does the inquiry charge a card and pool access?",
            "Will the inquiry charge my card and include breakfast?",
            "Will the booking form collect a deposit and add airport pickup?",
            "Does the inquiry charge my card? Can I bring pets?",
            "After my inquiry, can I get a refund on my card?",
            "¿Puedo pagar después de recibir la cotización de la solicitud?",
            "¿Me cobran al enviar la solicitud y cómo solicito un reembolso?",
            "¿Me cobran al enviar la solicitud e incluye desayuno?",
            "¿Mi solicitud cobra la tarjeta y ofrece desayuno?",
            "¿Mi solicitud cobra la tarjeta? ¿Puedo cancelar mi reserva?",
        )
        create = Mock(return_value=completed_openai_response("MLADIS can confirm the terms for your request."))
        fake = SimpleNamespace(responses=SimpleNamespace(create=create))
        for question in questions:
            with self.subTest(question=question):
                self.assertFalse(AgentInquiryGuidance.is_inquiry_payment_question(question))
                self.assertIsNone(LocalAgentFAQService().match(question))
                result = BookingAgentService(api_key="fixture-key", client=fake).reply(self.ask(question))
                metadata = AgentConversation.objects.get(pk=result.conversation_id).metadata
                self.assertEqual(metadata["agent_mode"], "openai")
                self.assertIn(question, create.call_args.kwargs["input"])
        self.assertEqual(create.call_count, len(questions))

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
        stay = BookableItem.objects.create(
            name="Fixture booking stay", category=BookingCategory.STAY,
            slug="fixture-booking-guidance", short_description="Local test stay.",
        )
        for message, spanish in (
            ("How do I book a stay?", False),
            ("¿Cómo hago una reserva?", True),
        ):
            for mode, key in (("setup", ""), ("fallback", "fixture-key")):
                with self.subTest(mode=mode, spanish=spanish):
                    result = BookingAgentService(api_key=key, client=fake).reply(self.ask(message, item_id=stay.pk))
                    self.check_policy(result.reply, spanish=spanish)
                    self.assertEqual(AgentConversation.objects.get(pk=result.conversation_id).metadata["agent_mode"], mode)
        self.assertEqual(create.call_count, 2)

    def test_prompt_prefers_current_policy_and_retains_non_payment_context(self):
        legacy = "After submitting the booking form, complete the $200 authorization hold through Stripe."
        correct_mixed = "Quiet hours start at 10 PM; damage deposit terms are confirmed separately."
        stay = BookableItem.objects.create(
            name="Fixture stay", category=BookingCategory.STAY, slug="fixture-stay-guidance",
            short_description=legacy, description="Kitchen and dining area.",
        )
        HouseRule.objects.create(item=stay, title="Quiet hours", description="Keep noise down after 10 PM.")
        HouseRule.objects.create(item=stay, title="Property terms", description=correct_mixed)
        AgentConversation.objects.create(
            item=stay, session_id="policy-fixture", last_user_message="Is the kitchen available?",
            last_agent_reply="Use the kitchen during your stay. " + legacy + " Check-in details are sent separately.",
        )
        create = Mock(return_value=completed_openai_response(AgentInquiryGuidance.policy()))
        fake = SimpleNamespace(responses=SimpleNamespace(create=create))
        with (
            patch("bookings.agent_faq.LocalAgentFAQService.match", return_value=None),
            patch("bookings.services._repo_knowledge_snippets", return_value=("Concierge transport by request. " + legacy,)),
            patch("bookings.services._agent_knowledge_source_snippets", return_value=(legacy + " Wi-Fi is available.",)),
        ):
            message = "Does an inquiry charge my card, and what are the quiet hours?"
            result = BookingAgentService(api_key="fixture-key", client=fake).reply(self.ask(message, item_id=stay.pk))
        self.check_policy(result.reply)
        instructions = create.call_args.kwargs["instructions"]
        self.assertIn("authoritative inquiry policy", instructions)
        self.assertIn(AgentInquiryGuidance.NO_PAYMENT, instructions)
        context = create.call_args.kwargs["input"]
        self.assertIn(AgentInquiryGuidance.NO_PAYMENT, context)
        self.assertNotIn(legacy, context)
        for fact in (
            "Quiet hours: Keep noise down after 10 PM.", correct_mixed, "Kitchen and dining area.",
            "Concierge transport by request.", "Wi-Fi is available.", "Use the kitchen during your stay.",
            "Check-in details are sent separately.",
        ):
            self.assertIn(fact, context)

    def test_context_filter_preserves_valid_separate_payment_and_removes_only_bad_clauses(self):
        for text, expected in (
            ("Quiet hours start at 10 PM; damage deposit terms are confirmed separately.",
             "Quiet hours start at 10 PM; damage deposit terms are confirmed separately."),
            ("Quiet hours start at 10 PM; the booking form starts checkout; welcome home.",
             "Quiet hours start at 10 PM; welcome home."),
            ("Quiet hours start at 10 PM and the booking form starts checkout.",
             "Quiet hours start at 10 PM"),
            ("At submission, the form charges your card for a separate refundable deposit.",
             ""),
            ("Quiet hours start at 10 PM and at submission the form charges your card for a separate refundable deposit.",
             "Quiet hours start at 10 PM"),
            ("Submitting an inquiry does not authorize your card. Any later payment is separate.",
             "Submitting an inquiry does not authorize your card. Any later payment is separate."),
            ("Horario de silencio a las 10 PM; al enviar el formulario se cobra un depósito.",
             "Horario de silencio a las 10 PM"),
            ("Our house rules apply, and the booking form starts checkout.",
             "Our house rules apply"),
            ("The pool is shared; at submission the form charges your card.",
             "The pool is shared"),
            ("No charges are collected at submission of an inquiry.",
             "No charges are collected at submission of an inquiry."),
        ):
            with self.subTest(text=text):
                self.assertEqual(AgentInquiryGuidance.context_lines(text), expected)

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
