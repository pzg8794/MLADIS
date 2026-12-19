from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from .models import SiteSettings
from .services import AgentInstance
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES)
class SettingsSectionTests(TestCase):
    url = "/api/ops/settings/"

    def setUp(self):
        self.editor = get_user_model().objects.create_superuser("review", "review@example.test")
        self.client.force_login(self.editor)

    def test_agent_policy_uses_existing_agent_and_audit(self):
        data = dict(section="agent", revision=SiteSettings.current().updated_at.isoformat(), agent_question_limit="0")

        def save(**changes):
            return self.client.post(self.url, {**data, **changes}, content_type="application/json")

        for invalid in ("-1", "32768", "0.5", "", None):
            self.assertEqual(save(agent_question_limit=invalid).status_code, 400)
        self.assertEqual(save(site_name="no").status_code, 400)
        self.assertEqual(save().json()["profile"]["agent"]["limit"], 0)
        self.assertEqual(AgentInstance.from_request(None).question_limit, 0)
        self.assertEqual(save(agent_question_limit="2").status_code, 409)
        self.assertEqual(LogEntry.objects.filter(user=self.editor).count(), 1)
        self.client.force_login(get_user_model().objects.create_user("restricted", is_staff=True))
        self.assertEqual(save().status_code, 403)

    def test_knowledge_directory_permissions_and_filters(self):
        from .models import AgentFAQ, AgentKnowledgeSource

        AgentFAQ.objects.create(question="Offline question", answer="never expose this", is_active=False)
        AgentKnowledgeSource.objects.create(title="Desk rules", body="private fixture")
        response = self.client.get(self.url, {"directory":"faqs", "status":"inactive", "search":"Offline"})
        self.assertNotContains(response, "never expose this")
        rows = response.json()["items"]
        self.assertEqual([row["title"] for row in rows], ["Offline question"])
        self.assertEqual(self.client.get(rows[0]["url"]).status_code, 200)
        self.assertNotContains(self.client.get(self.url, {"directory":"sources"}), "private fixture")
        self.assertEqual(self.client.get(self.url, {"directory":"faqs","page":"0"}).status_code, 400)
        self.client.force_login(get_user_model().objects.create_user("viewer", is_staff=True))
        self.assertNotIn("faqs", self.client.get(self.url).json()["profile"]["directories"])
        self.assertEqual(self.client.get(self.url, {"directory":"faqs"}).status_code, 403)

    def test_staff_and_groups_respect_model_permissions(self):
        from django.contrib.auth.models import Group, Permission
        from .models import AdminAccess

        Group.objects.create(name="Night desk")
        AdminAccess.objects.create(name="Manager", email="not-in-index@example.test")
        get_user_model().objects.create_user("guest")
        response = self.client.get(self.url, {"directory":"staff"}).json()
        self.assertEqual([row["title"] for row in response["items"]], ["review"])
        self.assertNotContains(self.client.get(self.url, {"directory":"access"}), "not-in-index")
        staff = get_user_model().objects.create_user("operator", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="view_group"))
        self.client.force_login(staff)
        for key in ("access", "staff"):
            self.assertEqual(self.client.get(self.url, {"directory":key}).status_code, 403)
        self.assertFalse(self.client.get(self.url).json()["profile"]["directories"]["groups"]["add"])
        group = self.client.get(self.url, {"directory":"groups","search":"Night"}).json()["items"][0]
        self.assertEqual(group["title"], "Night desk")
        self.assertEqual(self.client.get(group["url"]).status_code, 200)
