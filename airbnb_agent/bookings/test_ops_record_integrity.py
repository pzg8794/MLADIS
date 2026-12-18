"""Cross-workspace checks against persisted records, not demonstration values."""

from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

from .interaction_eligibility import AgentInteractionEligibility
from .models import AgentConversation, DamageDeposit, SiteSettings
from .test_ops_deposits_workspace import operator, seed
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class OpsRecordTests(TestCase):
    def setUp(self):
        self.staff = operator()
        self.client.force_login(self.staff)

    def test_empty_agent_page_and_no_inaccessible_editor(self):
        page = self.client.get("/ops/agent/")
        self.assertContains(page, "No agent conversations")
        self.assertNotContains(page, "1,248")
        self.assertNotContains(page, reverse("admin:bookings_agentconversation_changelist"))
        self.assertEqual(page.context["summary_cards"][0]["value"], "0")
        self.assertEqual(self.client.get("/api/ops/agent/").json()["summary_cards"][1]["value"], "N/A")

    def test_agent_records_share_origin_and_response_mode(self):
        self.staff.groups.add(Group.objects.create(name=AgentInteractionEligibility.QA_GROUP))
        for i, (user, origin, mode) in enumerate([
            (None, "guest", "policy"), (None, "guest", "faq"), (self.staff, "guest", "setup"),
            (self.staff, None, "guardrail"), (None, None, "openai"),
        ]):
            metadata = {"agent_mode": mode}
            if origin:
                metadata["interaction_origin"] = origin
            AgentConversation.objects.create(
                session_id=str(i), last_user_message=mode, last_agent_reply="Fixture",
                user=user, metadata=metadata,
            )
        # Simulate pre-classification records lacking the immutable origin.
        for mode in ("openai", "guardrail"):
            AgentConversation.objects.filter(last_user_message=mode).update(metadata={"agent_mode": mode})
        page = self.client.get("/ops/agent/")
        self.assertEqual(page.context["faq_match"], dict(rate=33, matched=1, partial=1, other=1, total=3))
        api = self.client.get("/api/ops/agent/").json()
        summary = self.client.get("/api/ops/summary/").json()
        for rows in (page.context["conversation_rows"], api["conversations"], summary["agent_questions"]):
            self.assertCountEqual([row["mode"] for row in rows], ["faq", "policy", "openai"])
        self.assertEqual(api["summary_cards"][3]["value"], 0)

    def test_dashboard_only_counts_business_holds_with_evidence(self):
        data = seed("dashboard")
        for status in ["new", "requires_configuration", "checkout_created", "requires_capture"]:
            DamageDeposit.objects.create(**data, status=status)
        admin = seed("internal")
        admin["inquiry"].is_admin_test = True
        admin["inquiry"].save(update_fields=["is_admin_test"])
        DamageDeposit.objects.create(**admin, status="requires_capture", stripe_payment_intent_id="pi_internal")
        for currency in ("eur", "usd"):
            DamageDeposit.objects.create(**data, status="requires_capture", currency=currency,
                                         stripe_payment_intent_id="ref_" + currency)
        summary = self.client.get("/api/ops/summary/").json()
        card = summary["metrics"][1]
        self.assertEqual(card["value"], "200.00 EUR, 200.00 USD")
        self.assertEqual(card["trend_label"], "2 recorded holds")
        self.assertEqual(len(summary["reservations"]), 1)
        self.assertEqual(sum(d["status"] == "authorized" for d in summary["deposits"]), 2)

    def test_settings_require_permission_and_persist_to_public_summary(self):
        settings = SiteSettings.current()
        url = reverse("admin:bookings_sitesettings_change", args=[settings.pk])
        self.assertEqual(self.client.post(url, {"site_name": "Denied"}).status_code, 403)
        self.staff.is_superuser = True
        self.staff.save(update_fields=["is_superuser"])
        form = self.client.get(url).context["adminform"].form
        data = {field.name: field.value() for field in form if field.value() not in (None, False)
                and not field.field.widget.needs_multipart_form}
        data.update(site_name="Fixture local", logo_url="https://example.test/brand.png", _save="Save")
        response = self.client.post(url, data)
        if response.status_code == 200:
            self.fail(response.context["adminform"].form.errors.as_json())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(SiteSettings.current().site_name, "Fixture local")
        self.assertContains(self.client.get("/api/ops/settings/"), "Fixture local")
        self.assertContains(self.client.get("/api/site/summary/"), "https://example.test/brand.png")
