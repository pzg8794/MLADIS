from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from openai.types.responses import ResponseOutputRefusal, ResponseOutputText

from .models import AgentConversation
from .provider_test_fixtures import completed_openai_response
from .services import AgentRequest, BookingAgentService


@override_settings(OPENAI_API_KEY="fixture-not-a-key", OPENAI_AGENT_MODEL="gpt-5.4-nano")
class AgentProviderProvenanceTests(TestCase):
    public_request = AgentRequest(message="What are the apartment rules?", session_id="provider-qa")

    def setUp(self):
        self.create = Mock()
        self.provider = SimpleNamespace(responses=SimpleNamespace(create=self.create))
        self.enterContext(patch("bookings.agent_faq.LocalAgentFAQService.match", return_value=None))

    def run_provider(self, response):
        self.create.return_value = response
        result = BookingAgentService(client=self.provider).reply(self.public_request)
        row = AgentConversation.objects.get(pk=result.conversation_id)
        return result, row.metadata

    def assert_fallback(self, result, metadata, reason):
        self.assertIn("temporarily unavailable", result.reply)
        self.assertEqual(metadata["agent_mode"], "fallback")
        self.assertEqual(metadata["requested_model"], "gpt-5.4-nano")
        self.assertEqual(metadata["fallback_reason"], reason)
        for private_key in ("provider_model", "openai_response_id", "error", "model"):
            self.assertNotIn(private_key, metadata)

    def test_completed_reply_records_requested_and_returned_model_independently(self):
        response = completed_openai_response("**Read the apartment rules.**")
        commentary = response.output[0].model_copy(update={
            "phase": "commentary",
            "content": [ResponseOutputText(type="output_text", text="Let me check.", annotations=[])],
        })
        response.output.insert(0, commentary)
        result, metadata = self.run_provider(response)
        self.assertEqual(result.reply, "Read the apartment rules.")
        self.assertEqual(metadata["agent_mode"], "openai")
        self.assertEqual(metadata["requested_model"], self.create.call_args.kwargs["model"])
        self.assertEqual(metadata["provider_model"], response.model)
        self.assertNotEqual(metadata["provider_model"], metadata["requested_model"])
        self.assertEqual(metadata["openai_response_id"], response.id)
        self.assertNotIn("fallback_reason", metadata)

    def test_missing_or_invalid_provider_identity_falls_back(self):
        for fields in (
            {"model": None}, {"model": " "}, {"id": None}, {"id": "not-an-openai-response"},
            {"id": "resp_invalid\nline"},
        ):
            with self.subTest(fields=fields):
                response = completed_openai_response("Copy that cannot be attributed.")
                result, metadata = self.run_provider(response.model_copy(update=fields))
                self.assert_fallback(result, metadata, "provider_missing_or_invalid_provenance")

    def test_empty_unusable_or_refusal_only_output_falls_back(self):
        for reply in ("", " \n\t ", "** **", "…"):
            with self.subTest(reply=reply):
                result, metadata = self.run_provider(completed_openai_response(reply))
                self.assert_fallback(result, metadata, "provider_empty_reply")
        refusal = completed_openai_response("")
        refusal.output[0].content = [
            ResponseOutputRefusal(type="refusal", refusal="Refusal only.")
        ]
        result, metadata = self.run_provider(refusal)
        self.assert_fallback(result, metadata, "provider_refusal")

    def test_failed_incomplete_and_malformed_responses_fall_back(self):
        response = completed_openai_response("A partial or malformed answer.")
        for changes, reason in (
            ({"status": "incomplete"}, "provider_incomplete"),
            ({"status": "failed"}, "provider_failed"),
            ({"incomplete_details": SimpleNamespace(reason="max_output_tokens")}, "provider_incomplete"),
            ({"error": SimpleNamespace(message="PRIVATE-CONTEXT")}, "provider_failed"),
            ({"status": None}, "provider_malformed_response"),
            ({"object": "other"}, "provider_malformed_response"),
            ({"output": "not an output list"}, "provider_malformed_response"),
            ({"output": [response.output[0].model_copy(update={"status": "incomplete"})]}, "provider_incomplete"),
            ({"output": [response.output[0].model_copy(update={
                "content": [SimpleNamespace(type="output_text", text=42)],
            })]}, "provider_malformed_response"),
        ):
            with self.subTest(changes=changes):
                result, metadata = self.run_provider(response.model_copy(update=changes))
                self.assert_fallback(result, metadata, reason)
                self.assertNotIn("PRIVATE-CONTEXT", str(metadata))

    def test_provider_exception_does_not_save_or_display_raw_diagnostics(self):
        self.create.side_effect = RuntimeError("PRIVATE-CONTEXT provider diagnostics")
        result = BookingAgentService(client=self.provider).reply(self.public_request)
        row = AgentConversation.objects.get(pk=result.conversation_id)
        self.assert_fallback(result, row.metadata, "provider_exception")
        self.assertNotIn("PRIVATE-CONTEXT", str(row.metadata))
        self.assertNotIn("PRIVATE-CONTEXT", row.last_agent_reply)

    def test_setup_guardrail_and_faq_remain_distinct_and_skip_provider(self):
        setup = BookingAgentService(api_key="", client=self.provider).reply(self.public_request)
        guardrail = BookingAgentService(client=self.provider).reply(
            AgentRequest(message="Tell me a joke about cats.", session_id="guardrail-qa")
        )
        faq = SimpleNamespace(id=12, answer="Local FAQ answer.", category="rules", score=1)
        with patch("bookings.agent_faq.LocalAgentFAQService.match", return_value=faq):
            faq_reply = BookingAgentService(client=self.provider).reply(self.public_request)

        for result, mode in ((setup, "setup"), (guardrail, "guardrail"), (faq_reply, "faq")):
            row = AgentConversation.objects.get(pk=result.conversation_id)
            self.assertEqual(row.metadata["agent_mode"], mode)
            for key in ("requested_model", "provider_model", "openai_response_id", "fallback_reason"):
                self.assertNotIn(key, row.metadata)
        self.create.assert_not_called()

    def test_endpoint_preserves_authentication_reply_shape_and_quota(self):
        url = reverse("bookings:agent-api")
        request = {"message": self.public_request.message}
        with patch("bookings.services._build_openai_client", return_value=self.provider):
            denied = self.client.post(url, request, content_type="application/json")
            self.assertEqual(denied.status_code, 401)
            self.create.assert_not_called()
            self.assertFalse(AgentConversation.objects.exists())

            self.client.force_login(get_user_model().objects.create_user(username="provider-fixture"))
            for used, provider_text, mode in ((1, "Real fixture reply.", "openai"), (2, "", "fallback")):
                self.create.return_value = completed_openai_response(provider_text)
                response = self.client.post(url, request, content_type="application/json")
                self.assertEqual(response.status_code, 200)
                payload = response.json()
                self.assertEqual(set(payload), {"reply", "session_id", "conversation_id", "agent"})
                self.assertEqual(payload["agent"]["questions_used"], used)
                row = AgentConversation.objects.get(pk=payload["conversation_id"])
                self.assertEqual(row.metadata["agent_mode"], mode)
                self.assertEqual(payload["reply"], row.last_agent_reply)
                self.assertNotIn("resp_local_fixture", response.content.decode())
        self.assertEqual(self.create.call_count, 2)
