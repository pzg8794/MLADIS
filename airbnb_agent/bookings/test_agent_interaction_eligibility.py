import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

from .data_lake import MLADISDataLakeExporter
from .interaction_eligibility import AgentInteractionEligibility as Eligibility
from .interaction_lake import AnonymousInteractionLakeWriter
from .interaction_learning import AnonymousInteractionRepository, InteractionLearningService
from .models import AgentConversation


@override_settings(MLADIS_DATASTORE_LIVE_SYNC_DRIVE=False, OPENAI_API_KEY="")
class AgentInteractionEligibilityTests(TestCase):
    def setUp(self):
        scratch = self.enterContext(TemporaryDirectory())
        self.root = Path(scratch)
        self.enterContext(self.settings(MLADIS_DATASTORE_ROOT=str(self.root / "live")))
        self.path = self.root / "live/INTERACTIONS/anonymous_interactions.jsonl"
        self.mirror = self.enterContext(patch("bookings.data_lake.DataLakeDriveMirror.copy_path"))
        self.qa_group = Group.objects.create(name=Eligibility.QA_GROUP)
        self.qa = get_user_model().objects.create_user(username="software-canary")
        self.qa.groups.add(self.qa_group)
        self.guest = get_user_model().objects.create_user(username="other-user")
        # A differently named group is not the designated QA mechanism.
        self.guest.groups.add(Group.objects.create(name="MLADIS staff training"))
        self.mirror.reset_mock()

    def conversation(self, user, topic, **kwargs):
        fields = {
            "user": user,
            "session_id": f"local-fixture-{topic}",
            "last_user_message": f"{topic} question.",
            "last_agent_reply": "Local fixture answer.",
            "question_topic": topic,
        }
        fields.update(kwargs)
        return AgentConversation.objects.create(**fields)

    def test_direct_create_records_qa_for_audit_without_build_append_or_mirror(self):
        with patch.object(AnonymousInteractionLakeWriter, "build_record") as build:
            row = self.conversation(self.qa, "synthetic")
            self.assertIsNone(AnonymousInteractionLakeWriter(self.root).build_agent_record(row))
        build.assert_not_called()
        self.mirror.assert_not_called()
        self.assertFalse(self.path.exists())
        row.refresh_from_db()
        self.assertEqual(row.metadata[Eligibility.METADATA_KEY], Eligibility.SYNTHETIC)
        self.assertEqual(row.last_agent_reply, "Local fixture answer.")
        self.assertFalse(self.qa.is_staff)
        self.assertFalse(self.qa.get_all_permissions())

    def test_live_writer_and_learn_keep_normal_redacted_interactions_only(self):
        self.conversation(
            self.guest, "arrival",
            visitor_name="Sample Visitor",
            last_user_message="Arrival question from Sample Visitor (visitor@example.test).",
        )
        original = self.path.read_bytes()
        self.assertNotIn(b"Sample Visitor", original)
        self.assertNotIn(b"visitor@example.test", original)
        self.mirror.reset_mock()
        self.conversation(self.qa, "synthetic")
        self.assertEqual(self.path.read_bytes(), original)
        self.mirror.assert_not_called()
        output = self.root / "local-learn.json"
        result = InteractionLearningService().learn(AnonymousInteractionRepository(self.path), output)
        payload = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(result.accepted_records, 1)
        self.assertEqual([item["name"] for item in payload["intents"]], ["arrival"])

    def test_exports_exclude_snapshots_after_rename_group_removal_and_account_deletion(self):
        self.conversation(self.guest, "arrival")
        row = self.conversation(self.qa, "synthetic")
        self.qa.username = "renamed-account"
        self.qa.save(update_fields=["username"])
        self.qa.groups.clear()
        self.qa.delete()
        row.refresh_from_db()
        row.metadata = {Eligibility.METADATA_KEY: Eligibility.GUEST, "note": "Audit note"}
        row.save(update_fields=["metadata"])
        row.refresh_from_db()
        self.assertIsNone(row.user_id)
        self.assertEqual(row.metadata[Eligibility.METADATA_KEY], Eligibility.SYNTHETIC)
        self.assertEqual(row.metadata["note"], "Audit note")

        for redacted in (False, True):
            with self.subTest(redacted=redacted):
                root = self.root / str(redacted)
                keys = ["agent_conversations", "anonymous_interactions"]
                result = MLADISDataLakeExporter(root, redacted=redacted).export(collections=keys)
                self.assertEqual(result.collection_counts, dict.fromkeys(keys, 1))
                for key in keys:
                    export = next(root.rglob(key + ".jsonl"))
                    parsed = [json.loads(line) for line in export.read_text(encoding="utf-8").splitlines()]
                    self.assertEqual([record["data"]["topic"] for record in parsed], ["arrival"])
                    text = parsed[0]["data"]["turns"][0]["text"]
                    self.assertEqual(text, "[redacted]" if redacted else "arrival question.")

    def test_legacy_known_qa_and_unresolved_classification_do_not_enter_learning(self):
        qa = self.conversation(self.qa, "legacy-qa")
        guest = self.conversation(self.guest, "legacy-guest")
        # Model legacy rows and an explicit unresolved origin without a migration.
        AgentConversation.objects.filter(pk__in=[qa.pk, guest.pk]).update(metadata={})
        qa.refresh_from_db()
        guest.refresh_from_db()
        writer = AnonymousInteractionLakeWriter(self.root)
        self.assertIsNotNone(writer.build_agent_record(guest))
        self.assertIsNone(writer.build_agent_record(qa))
        guest.metadata[Eligibility.METADATA_KEY] = Eligibility.UNRESOLVED
        self.assertIsNone(writer.build_agent_record(guest))
        self.assertIsNone(writer.build_agent_record(AgentConversation(user_id=999999)))

    def test_agent_api_ignores_client_classification_and_preserves_audit_and_quota(self):
        endpoint = reverse("bookings:agent-api")
        for user, offered, expected in (
            (self.qa, Eligibility.GUEST, Eligibility.SYNTHETIC),
            (self.guest, Eligibility.SYNTHETIC, Eligibility.GUEST),
        ):
            with self.subTest(expected=expected):
                self.client.force_login(user)
                result = self.client.post(
                    endpoint,
                    {
                        "message": "What are the apartment rules?",
                        "user_id": self.guest.pk if user == self.qa else self.qa.pk,
                        "metadata": {Eligibility.METADATA_KEY: offered},
                        Eligibility.METADATA_KEY: offered,
                    },
                    content_type="application/json",
                )
                self.assertEqual(result.status_code, 200)
                payload = result.json()
                self.assertTrue(payload["reply"])
                self.assertEqual(payload["agent"]["questions_used"], 1)
                row = AgentConversation.objects.get(pk=payload["conversation_id"], user=user)
                self.assertEqual(row.metadata[Eligibility.METADATA_KEY], expected)
                self.assertEqual(self.path.exists(), expected == Eligibility.GUEST)

    def test_direct_create_overwrites_caller_classification(self):
        row = self.conversation(self.qa, "synthetic", metadata={Eligibility.METADATA_KEY: Eligibility.GUEST})
        self.assertEqual(row.metadata[Eligibility.METADATA_KEY], Eligibility.SYNTHETIC)
        self.assertFalse(self.path.exists())
