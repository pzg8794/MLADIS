import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import skipUnless
from unittest.mock import Mock, patch
from uuid import uuid4

from django.db import transaction

from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, TransactionTestCase, override_settings

from .maintenance_history import WebsiteHistory
from .maintenance_sync import MaintenanceQueue, WorkOrderArchive, WorkOrderPublisher
from .models import MaintenanceEvent
from .services import MaintenanceDescriptionResult
from .test_calendar_workspace import calendar_reservation, calendar_stay
from .test_ops_guest_workspace import manager
from .test_signin_contracts import TEST_STORAGES


URL = "/ops/maintenance/"
NEW = URL + "?editor=new"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


def fixtures():
    user = manager()
    user.user_permissions.add(*Permission.objects.filter(codename__in=[
        "add_maintenanceevent", "change_maintenanceevent"]))
    stay = calendar_stay("workshop")
    return user, stay, calendar_reservation(stay)


@override_settings(STORAGES=TEST_STORAGES)
class WorkOrders(TestCase):
    def setUp(self):
        self.user, self.stay, self.booking = fixtures()
        self.client.force_login(self.user)
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.enterContext(override_settings(MEDIA_ROOT=media.name))
        self.values = dict(item=self.stay.pk, title="Fan repair", work_type="repair", status="draft",
                           cost_amount="12.30", cost_currency="USD", reported_at="2026-04-05T10:00",
                           payment_status="pending", priority="High", booking=self.booking.pk,
                           version=self.token(NEW))

    def token(self, url):
        return self.client.get(url).context["form"]["version"].value()

    def test_feature_orders_are_idempotent_and_keep_existing_work(self):
        from operations.models import OperationsWorkItem
        url = URL + "?section=website"
        self.assertEqual(self.client.get(url).status_code, 403)
        self.user.user_permissions.add(Permission.objects.get(codename="view_operationsworkitem"))
        history = WebsiteHistory()
        initial = OperationsWorkItem.objects.count()
        count = history.register()
        self.assertEqual(OperationsWorkItem.objects.count(), initial)
        self.assertEqual(history.register(apply=True), count)
        self.assertEqual(len(history.items()), len(history.orders))
        item = history.items()["mladis-feature-ops-calendar-workspace"]
        item.title = "Preserve owner edits"
        item.mark_done()
        item.save()
        self.assertEqual(history.register(apply=True), 0)
        item.refresh_from_db()
        self.assertTrue(item.is_done)
        self.assertEqual(item.title, "Preserve owner edits")
        self.assertEqual(OperationsWorkItem.objects.count(), initial + count)
        view = self.client.get(url + "&q=ffb00ef&area=ops.calendar.workspace")
        self.assertContains(view, "ops.calendar.navigation")
        self.assertContains(view, "Done")
        self.assertContains(view, "Jobs for Calendar", count=1)
        self.assertContains(view, "Sync Airbnb calendars and reconcile reservations")
        match = self.client.get(url + "&q=blocked+dates")
        self.assertEqual([r["item"].pk for r in match.context["website"]["rows"]], [item.pk])
        self.assertEqual(view.context["website"]["page"].paginator.count, 1)
        self.assertNotContains(self.client.get(URL + "?export=csv"), "ops.calendar")
        self.assertFalse(MaintenanceEvent.objects.exists())
        self.assertEqual(self.client.get(URL).context["summary_cards"][2]["value"], "0.00")

    def test_empty_and_permissions(self):
        body = self.client.get(URL)
        self.assertContains(body, "No work orders recorded yet")
        self.assertNotContains(body, "AC not cooling")
        self.user.user_permissions.clear()
        self.assertEqual(self.client.post(NEW, self.values).status_code, 403)
        self.assertEqual(self.client.get(NEW).status_code, 403)
        self.assertNotEqual(Client().get(URL + "?export=csv").status_code, 200)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post(NEW, self.values).status_code, 403)

    def test_draft_duplicate_edit_conflict_and_timeline(self):
        response = self.client.post(NEW, self.values)
        self.assertEqual(response.status_code, 302)
        self.client.post(NEW, self.values)
        order = MaintenanceEvent.objects.get()
        self.assertEqual(order.booking, self.booking)
        self.assertEqual(order.reported_at.hour, 14)
        self.assertContains(self.client.get(response.url), "High")
        edit = URL + f"?work_order={order.pk}&editor=edit"
        values = dict(self.values, title="Fan replacement", version=self.token(edit))
        self.assertEqual(self.client.post(edit, values).status_code, 302)
        self.assertEqual(self.client.post(edit, dict(values, title="Lost")).status_code, 409)
        self.assertContains(self.client.get(response.url), "Notes", status_code=200)
        order.refresh_from_db()
        self.assertEqual(order.title, "Fan replacement")
        self.assertEqual(self.client.get(URL + f"?work_order={order.pk}&report=1").status_code, 409)

    def test_validation(self):
        other = calendar_stay("second")
        for change, key in [
            (dict(status="logged"), "photos"), (dict(item=other.pk), "booking"),
            (dict(cost_amount="-1"), "cost_amount"), (dict(payment_status="paid"), "proof_of_payment_ref"),
            (dict(photos=SimpleUploadedFile("invalid.png", b"not a picture")), "photos"),
            (dict(started_at="2025-01-04T12:00", completed_at="2025-01-03T12:00"), "completed_at"),
        ]:
            response = self.client.post(NEW, dict(self.values, **change))
            self.assertEqual(response.status_code, 422)
            self.assertIn(key, response.context["form"].errors)
        self.assertFalse(MaintenanceEvent.objects.exists())

    def test_photos_private_report_and_draft_ai(self):
        response = self.client.post(NEW, dict(self.values, status="completed", description="Replaced",
                                    admin_notes="internal-only", photos=[SimpleUploadedFile("a.png", PNG),
                                                                        SimpleUploadedFile("b.png", PNG)]))
        event = MaintenanceEvent.objects.get()
        self.assertEqual(event.photo_count, 2)
        self.assertEqual(event.photos.filter(is_cover=True).count(), 1)
        detail = self.client.get(response.url).context["detail"]
        url = detail["photos"][0]["url"]
        self.assertEqual(b"".join(self.client.get(url).streaming_content), PNG)
        self.assertEqual(Client().get(url).status_code, 302)
        report = self.client.get(detail["report_url"])
        self.assertContains(report, "Replaced")
        self.assertNotContains(report, "internal-only")
        with patch("bookings.services.MaintenanceVisionAgent.describe",
                   return_value=MaintenanceDescriptionResult("Proposed", [], "high", "test")):
            suggestion = self.client.post(detail["edit_url"] + "&preview=1")
            self.assertEqual(suggestion.json()["description"], "Proposed")
        event.refresh_from_db()
        self.assertEqual(event.description, "Replaced")

    def test_filters_paging_and_currency_safe_export(self):
        for i in range(12):
            MaintenanceEvent.objects.create(item=self.stay, title=f"=Fixture {i}", status="logged",
                                            created_by=self.user, cost_amount=10, cost_currency="DOP" if i else "USD")
        self.client.post(NEW, self.values)
        page = self.client.get(URL, {"page": 2})
        self.assertEqual(len(page.context["rows"]), 5)
        self.assertContains(page, "DOP 110.00 / USD 10.00")
        page = self.client.get(URL, {"tab": "pending", "q": "Fan"})
        self.assertEqual(len(page.context["rows"]), 1)
        self.assertEqual(self.client.get(URL, {"tab": "open"}).context["page"].paginator.count, 13)
        self.assertContains(self.client.get(URL + "?export=csv"), "'=Fixture")
        event = MaintenanceEvent.objects.get(title="Fan repair")
        self.assertEqual(len(self.client.get(URL, {"export": "csv", "chosen": event.pk}).content.splitlines()), 2)
        self.assertEqual(self.client.get(URL + "?work_order=invalid").status_code, 404)


@skipUnless(os.environ.get("QA_OUTPUT"), "Isolated maintenance browser only")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class MaintenanceBrowser(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_workspace(self):
        user, stay, booking = fixtures()
        user.user_permissions.add(Permission.objects.get(codename="view_operationsworkitem"))
        WebsiteHistory().register(apply=True)
        for i in range(10):
            MaintenanceEvent.objects.create(item=stay, title=f"Inspection {i}", status="draft",
                                            cost_amount=0, created_by=user)
        root = Path(__file__).resolve().parents[2]
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            subprocess.run([os.environ["QA_NODE"], str(root / "frontend/tests/maintenance-workspace.test.cjs"),
                            os.environ["QA_OUTPUT"]], env={**os.environ, "QA_ORIGIN": self.live_server_url},
                           check=True, timeout=140)
            self.assertEqual(MaintenanceEvent.objects.filter(status="completed", booking=booking).count(), 3)


class WorkOrderVersions(TransactionTestCase):
    def test_after_commit_only_rollback_coalescing_and_retry(self):
        user, stay, booking = fixtures()
        with TemporaryDirectory() as tmp, patch.object(MaintenanceQueue, "root", Path(tmp)):
            queue = Path(tmp) / "pending"
            queue.mkdir()
            (Path(tmp) / "config.json").touch(mode=0o600)
            order = MaintenanceEvent.objects.create(item=stay, booking=booking, title="Example", status="draft",
                                                    created_by=user, cost_amount=5)
            self.assertFalse(list(queue.iterdir()))
            config = dict(folder="owner", remote="example")
            with patch.object(MaintenanceQueue, "config", return_value=config), self.settings(RUNNING_TESTS=False), \
                    patch.object(WorkOrderPublisher, "publish") as publish:
                with transaction.atomic():
                    order.save()
                    transaction.set_rollback(True)
                self.assertFalse(list(queue.iterdir()))
                with transaction.atomic():
                    order.save()
                    order.save()
                    self.assertFalse(list(queue.iterdir()))
                pending, = queue.iterdir()
                self.assertNotIn("guest_email", pending.read_text())
                publish.side_effect = TimeoutError
                with self.assertRaises(TimeoutError):
                    MaintenanceQueue.run()
                self.assertTrue(pending.exists())
                publish.side_effect = None
                publish.return_value = {"head": "example"}
                self.assertEqual(MaintenanceQueue.run(), 1)
                self.assertFalse(list(queue.iterdir()))

    def test_archive_rejects_public_permissions(self):
        drive = WorkOrderArchive(dict(folder="example", remote="example", versions="private"))
        permissions = json.dumps([{"type": "anyone", "role": "reader"}])
        drive.run = Mock(return_value=json.dumps([{"Name": "versions", "Metadata": {"permissions": permissions}}]))
        with self.assertRaises(ValueError):
            drive.put_file("example", "version-example.json", "abc")
        self.assertEqual(drive.run.call_count, 1)

    def test_versions_release_once_and_preserve_reopened_history(self):
        git, archive = Mock(), Mock()
        git.head.return_value = "base"
        archive.store.return_value = dict(sha256="abc", id="protected")
        refs, releases, commits, trees = {}, {}, {}, {}

        def api(repo, route, **data):
            if route.startswith("/git/matching-refs/"):
                return [{"ref": "refs/" + k, "object": {"sha": v}} for k, v in refs.items()]
            if route == "/git/refs":
                self.assertNotIn(data["ref"][5:], refs)
                refs[data["ref"][5:]] = data["sha"]
            elif route.startswith("/git/refs/"):
                self.assertFalse(data["force"])
                refs[route[10:]] = data["sha"]
            elif route == "/git/trees":
                sha = str(len(trees))
                trees[sha] = data["tree"][0]["content"].encode()
                return {"sha": sha}
            elif route == "/git/commits":
                commits[data["tree"]] = data["parents"][0]
                return {"sha": data["tree"]}
            elif route.startswith("/git/commits/"):
                sha = route.split("/")[-1]
                return {"tree": {"sha": sha}, "parents": [{"sha": commits.get(sha)}]}
            elif route == "/releases":
                releases[data["tag_name"]] = {**data, "draft": False}
            elif route.startswith("/releases/tags/"):
                tag = route.removeprefix("/releases/tags/")
                if tag not in releases:
                    raise subprocess.CalledProcessError(1, "gh", stderr=b"HTTP 404")
                return releases[tag]
            else:
                self.fail(route)

        def tree(repo, sha):
            if sha == "base":
                return {}
            body = trees[sha]
            return {"index.json": ("100644", hashlib.sha1(b"blob %d" % len(body) + bytes([0]) + body).hexdigest())}

        git.api.side_effect = api
        git.tree.side_effect = tree
        git.read.side_effect = lambda repo, sha: trees[sha]
        publisher = WorkOrderPublisher(git, archive, {"base": "base"})
        order = dict(maintenance_event_id=str(uuid4()), status="draft", pictures=[1], updated_at="2026-12-18",
                     description="private text", work_type="repair")
        draft = publisher.publish(order, {})
        self.assertFalse(releases)
        order["status"] = "completed"
        first = publisher.publish(order, draft)
        self.assertEqual(publisher.publish(order, draft), first)
        self.assertTrue(first["release"].endswith("/v001"))
        self.assertNotIn(b"private text", trees[first["head"]])
        order["status"] = "documented"
        current = publisher.publish(order, first)
        self.assertEqual(len(releases), 1)
        order["status"] = "in_progress"
        reopened = publisher.publish(order, current)
        order["status"] = "completed"
        second = publisher.publish(order, reopened)
        self.assertTrue(second["release"].endswith("/v002"))
        self.assertEqual(refs["tags/" + first["release"]], first["head"])
        self.assertEqual(len(releases), 2)
        self.assertEqual([state["revision"] for state in (draft, first, current, reopened, second)],
                         [1, 2, 3, 4, 5])
        with self.assertRaises(ValueError):
            publisher.publish(order, draft)
