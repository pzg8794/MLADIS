import base64
import csv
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
from django.core.exceptions import ValidationError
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
        self.assertEqual(self.client.get(url + "&feature=ops.calendar.workspace&panel=1").status_code, 403)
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
        self.assertEqual(view.context["page"].paginator.count, 1)
        view = self.client.get(view.context["rows"][0]["toggle_url"])
        self.assertContains(view, "ops.calendar.navigation")
        self.assertContains(view, "Done")
        self.assertContains(view, "Jobs for Preserve owner edits", count=1)
        panel = self.client.get(url + "&feature=ops.calendar.workspace&panel=1")
        self.assertContains(panel, "Jobs for Preserve owner edits", count=1)
        self.assertNotContains(panel, 'id="work-orders"')
        self.assertEqual(self.client.get(url + "&panel=1").status_code, 404)
        self.assertContains(view, "Sync Airbnb calendars and reconcile reservations")
        match = self.client.get(url + "&q=blocked+dates")
        self.assertEqual([r["feature"]["item"].pk for r in match.context["rows"]], [item.pk])
        self.assertEqual(view.context["page"].paginator.count, 1)
        self.assertNotContains(self.client.get(URL + "?section=property&export=csv"), "ops.calendar")
        self.assertContains(view, "$2,300–$4,200")
        self.assertEqual(self.client.get(URL).context["page"].paginator.count, len(history.orders))
        selected = self.client.get(URL, {"export": "csv", "chosen": "feature:ops.calendar.workspace"})
        rows = list(csv.DictReader(selected.content.decode().splitlines()))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["Estimated USD low"], "2300")
        self.assertEqual(rows[0]["Cost"], "")
        self.assertEqual(self.client.get(URL, {"section": "property"}).context["page"].paginator.count, 0)
        self.assertFalse(MaintenanceEvent.objects.exists())
        self.assertEqual(self.client.get(URL, {"section": "property"}).context["summary_cards"][2]["value"], "0.00")

    def test_each_feature_has_a_distinct_static_cover_not_evidence(self):
        from django.contrib.staticfiles import finders

        self.user.user_permissions.add(Permission.objects.get(codename="view_operationsworkitem"))
        history = WebsiteHistory()
        history.register(apply=True)
        images = set()
        for item in history.items().values():
            data = history.snapshot(item)
            self.assertEqual(data["pictures"], [])
            result = self.client.get(URL, {"feature": data["feature_id"]})
            cover = result.context["detail"]["illustration"]
            self.assertContains(result, cover, count=2)
            images.add(hashlib.sha256(Path(finders.find(cover)).read_bytes()).digest())
        self.assertEqual(len(images), len(history.orders))

    def test_mixed_orders_keep_property_costs_and_permissions_separate(self):
        WebsiteHistory().register(apply=True)
        order = MaintenanceEvent.objects.create(item=self.stay, title="Labor", status="draft",
                                                created_by=self.user, cost_amount=57)
        self.assertEqual(self.client.get(URL).context["page"].paginator.count, 1)
        self.assertEqual(self.client.get(URL, {"feature": "ops.calendar.workspace"}).status_code, 403)
        self.assertNotContains(self.client.get(URL + "?export=csv"), "ops.calendar")
        self.user.user_permissions.add(Permission.objects.get(codename="view_operationsworkitem"))
        page = self.client.get(URL)
        self.assertEqual(self.client.get(URL, {"section": "property"}).context["summary_cards"][2]["value"],
                         "USD 57.00")
        self.assertEqual(page.context["rows"][0]["id"], str(order.pk))
        self.assertIn("illustration", page.context["rows"][0])
        self.assertFalse(order.photos.exists())
        ids = [row["id"] for n in page.context["page"].paginator.page_range
               for row in self.client.get(URL, {"page": n}).context["rows"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), len(WebsiteHistory().orders) + 1)
        self.assertEqual(self.client.get(URL, {"property": self.stay.pk}).context["page"].paginator.count, 1)
        self.assertEqual(self.client.get(URL, {"section": "website"}).context["summary_cards"][2]["value"],
                         "$35,450–$68,200")
        deep = self.client.get(URL, {"feature": "ops.reports.workspace", "page": "1"})
        self.assertContains(deep, "Jobs for Reports")
        self.assertEqual(self.client.get(URL, {"feature": "bad.id"}).status_code, 404)

    def test_month_includes_website_once_without_mixing_actual_currencies(self):
        from datetime import datetime
        from .services import MaintenanceOperationsService
        history = WebsiteHistory()
        history.register(apply=True)
        service = MaintenanceOperationsService()
        service.now = datetime(2026, 12, 31, 12, tzinfo=service.ZONE)
        for currency in ("USD", "DOP"):
            MaintenanceEvent.objects.create(item=self.stay, title="Repair", status="draft",
                                            reported_at=service.now, created_by=self.user,
                                            cost_currency=currency, cost_amount="25.75")
        cost = service.page_payload(history=history)["summary_cards"][2]
        self.assertEqual(cost["value"], "$30,025.75–$57,525.75 / DOP 25.75")
        self.assertIn("$30,000–$57,500 est.", cost["trend"])
        service.now = service.now.replace(year=2027)
        self.assertEqual(service.page_payload(history=history)["summary_cards"][2]["value"], "0.00")

    def test_manual_ranges_follow_rate_and_reject_invalid_inputs(self):
        WebsiteHistory().register(apply=True)
        catalog = json.loads(WebsiteHistory.CATALOG.read_bytes())
        catalog["manual_rate_usd"] = 75
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "orders.json"
            with patch.object(WebsiteHistory, "CATALOG", path):
                path.write_text(json.dumps(catalog))
                self.assertEqual(self.client.get(URL, {"area": "ops.calendar.workspace"}).status_code, 403)
                self.user.user_permissions.add(Permission.objects.get(codename="view_operationsworkitem"))
                view = self.client.get(URL, {"area": "ops.calendar.workspace"})
                self.assertContains(view, "$3,450–$6,300")
                self.assertEqual(view.context["rows"][0]["feature"]["estimate"], "$3,450–$6,300")
                catalog["orders"][0]["jobs"][0]["hours"] = [12, 1]
                path.write_text(json.dumps(catalog))
                with self.assertRaises(ValidationError):
                    WebsiteHistory()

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
        row = self.client.get(URL).context["rows"][0]
        self.assertNotIn("illustration", row)
        self.assertIn(str(event.photos.get(is_cover=True).pk), row["cover_url"])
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
        # Earlier TransactionTestCases can flush the data-migration seed.
        from operations.models import OperationsWorkItem
        OperationsWorkItem.objects.get_or_create(slug="build-owner-only-operations-workboard",
                                                 defaults={"title": "Workboard"})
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
    def test_linux_handoff_requires_durable_ack_then_refreshes_local_status(self):
        from .maintenance_sync import LinuxRelay
        from .maintenance_version import digest, encode, FEATURE
        key = str(uuid4())
        data = dict(maintenance_event_id=key, pictures=[], status="draft")
        sha = digest(encode(data))
        with TemporaryDirectory() as tmp, patch.object(MaintenanceQueue, "root", Path(tmp)):
            root = Path(tmp)
            (root / "pending").mkdir()
            MaintenanceQueue.stage(data)
            relay = LinuxRelay(root)
            with patch.object(relay, "remote", side_effect=[b"{}", b"wrong"]):
                with self.assertRaisesRegex(ValueError, "Missing Linux"):
                    relay.transfer()
            self.assertEqual(len(list((root / "pending").iterdir())), 1)
            with patch.object(relay, "remote", side_effect=[b"{}", sha.encode()]):
                self.assertEqual(relay.transfer(), 1)
            MaintenanceQueue.stage(data)
            self.assertFalse(list((root / "pending").iterdir()))
            receipt = dict(feature=FEATURE, revision=2, id=key, snapshot=sha)
            with patch.object(relay, "remote", return_value=encode({key: receipt})):
                self.assertEqual(relay.transfer(), 0)
            self.assertFalse((root / ("sent-" + key + ".json")).exists())
            with patch.object(relay, "remote", return_value=encode({key: dict(receipt, revision=1)})):
                with self.assertRaisesRegex(ValueError, "regression"):
                    relay.transfer()

    def test_linux_archive_inspects_quota_interruption_before_retry(self):
        from scripts import maintenance_linux as worker
        archive = worker.Archive.__new__(worker.Archive)
        archive.folder, archive.files = "private", {}
        sha = worker.digest(b"test")
        row = {"ID": "immutable", "Hashes": {"sha256": sha}, "Size": 4,
               "Metadata": {"permissions": json.dumps([dict(type="user", role="owner")])}}
        archive.listing = Mock(return_value={"version-" + sha + ".json": row})
        archive.run = Mock(side_effect=subprocess.CalledProcessError(1, "copyto", stderr=b"Quota exceeded"))
        with TemporaryDirectory() as tmp, patch.object(worker, "STATE", Path(tmp)), patch.object(worker.time, "sleep"):
            self.assertEqual(archive.put(b"test")["id"], "immutable")
            self.assertEqual(archive.run.call_count, 1)
            row["Metadata"]["permissions"] = '[]'
            with self.assertRaisesRegex(ValueError, "Private owner"):
                archive.put(b"test")

    def test_worker_retries_the_same_submission_without_another_version(self):
        from scripts import maintenance_linux as worker
        from io import StringIO
        key = str(uuid4())
        data = dict(maintenance_event_id=key, pictures=[], status="draft",
                    work_type="repair", updated_at="2026-12-18")
        cfg = dict(types={"repair": "Repair"}, closed=["completed"])
        req = dict(data=data, sha=worker.digest(worker.encode(data)), serial="0"*20+"-"+key+".json")
        with TemporaryDirectory() as tmp, patch.object(worker, "INBOX", Path(tmp)), \
                patch.object(worker, "STATE", Path(tmp)), patch("sys.stdout", new=StringIO()):
            def submit(payload):
                with patch("sys.stdin", new=StringIO(json.dumps(payload))):
                    worker.receive()
            submit(req)
            submit(req)
            self.assertEqual(len(list(Path(tmp).glob("*.json"))), 1)
            with self.assertRaises(ValueError):
                submit(dict(req, serial="../" + req["serial"]))
            with self.assertRaises(ValueError):
                submit(dict(req, data=dict(data, status="completed")))
            git, archive = Mock(), Mock()
            result = worker.apply(data, {}, {}, cfg, git, archive)
            self.assertEqual(result["revision"], 1)
            self.assertEqual(worker.apply(data, result, {}, cfg, git, archive), result)
            self.assertEqual(git.publish.call_count, 1)
            self.assertEqual(archive.store.call_count, 1)
            git.check.assert_called_once_with(key, result)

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

    @patch("bookings.maintenance_sync.time.sleep")
    @patch("bookings.maintenance_sync.Drive", autospec=True)
    def test_archive_rechecks_ambiguous_write_through_pinned_folder(self, transport, sleep):
        drive = WorkOrderArchive(dict(folder="example", remote="example", versions="private"))
        acl = {"permissions": json.dumps([{"role": "owner", "type": "user"}])}
        folder = json.dumps([dict(Name="versions", ID="private", Metadata=acl)])
        item = dict(Name="v.json", ID="v", Size=4, Hashes={"sha256": "abc"})
        error = subprocess.CalledProcessError(1, ["rclone", "copyto"], stderr=b"rateLimitExceeded")
        drive.run = Mock(return_value=folder)
        child = transport.return_value
        child.root = "example:"
        item["Metadata"] = acl
        child.run.side_effect = ["[]", error, json.dumps([item])]
        self.assertEqual(drive.put_file("source", "v.json", "abc"), dict(id="v", bytes=4, sha256="abc"))
        transport.assert_called_once_with(dict(folder="private", remote="example", versions="private"))
        sleep.assert_called_once_with(35)
        self.assertEqual([c.args[0] for c in child.run.call_args_list], ["lsjson", "copyto", "lsjson"])
        self.assertEqual(child.run.call_args_list[1].args[2], "example:v.json")
        child.run.side_effect = [json.dumps([item, item])]
        with self.assertRaisesRegex(ValueError, "Ambiguous archive"):
            drive.put_file("source", "v.json", "abc")
        drive.run.return_value = folder.replace("private", "different")
        with self.assertRaisesRegex(ValueError, "folder drift"):
            drive.put_file("source", "v.json", "abc")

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

        order = dict(maintenance_event_id=WebsiteHistory.identity("ops.calendar.workspace"),
                     feature_id="ops.calendar.workspace", work_type="website", status="captured",
                     pictures=[], updated_at="2026-12-18", jobs=["Test"], revisions=["fixture"])
        start = publisher.publish(order, {})
        self.assertFalse(start["release"])
        order["status"] = "done"
        first = publisher.publish(order, start)
        order["status"] = "planned"
        reopened = publisher.publish(order, first)
        order["status"] = "done"
        second = publisher.publish(order, reopened)
        self.assertTrue(first["release"].endswith("/v001"))
        self.assertTrue(second["release"].endswith("/v002"))
        self.assertEqual(refs["tags/" + first["release"]], first["head"])
        order["feature_id"] = "ops.guests.workspace"
        with self.assertRaises(ValueError):
            publisher.publish(order, second)

    def test_feature_sync_replays_catalogue_and_committed_changes(self):
        from operations.models import OperationsWorkItem
        from operations.services import WorkboardService
        user, _, _ = fixtures()
        with TemporaryDirectory() as tmp, patch.object(MaintenanceQueue, "root", Path(tmp)):
            root = Path(tmp)
            queue = root / "pending"
            queue.mkdir()
            (root / "config.json").touch(mode=0o600)
            history = WebsiteHistory()
            OperationsWorkItem.objects.get_or_create(slug="build-owner-only-operations-workboard",
                                                     defaults={"title": "Workboard"})
            history.register(apply=True)
            item = history.items()["mladis-feature-ops-calendar-workspace"]
            with patch.object(MaintenanceQueue, "config", return_value={}), self.settings(RUNNING_TESTS=False):
                MaintenanceQueue.capture_features()
                MaintenanceQueue.capture_features()
                self.assertEqual(len(list(queue.iterdir())), len(history.orders))
                branch = history.identity("ops.calendar.workspace")
                versions = lambda: [json.loads(p.read_bytes()) for p in sorted(queue.glob(f"*-{branch}.json"))]
                self.assertEqual(len(versions()), 1)
                count = OperationsWorkItem.objects.count()
                with transaction.atomic():
                    WorkboardService().set_completion(user, item.pk, True)
                    transaction.set_rollback(True)
                self.assertEqual(len(versions()), 1)
                for done in (True, False, True):
                    WorkboardService().set_completion(user, item.pk, done)
                self.assertEqual([v["status"] for v in versions()], ["captured", "done", "planned", "done"])
                catalog = json.loads(history.CATALOG.read_bytes())
                entry = next(r for r in catalog["orders"] if r["id"] == "ops.calendar.workspace")
                entry["jobs"].append({"title": "Extra job", "hours": [1, 2]})
                source = root / "test.json"
                source.write_text(json.dumps(catalog))
                with patch.object(WebsiteHistory, "CATALOG", source):
                    MaintenanceQueue.capture_features()
                    MaintenanceQueue.capture_features()
                self.assertEqual(len(versions()), 5)
                self.assertEqual(len(versions()[-1]["jobs"]), 4)
                self.assertEqual(OperationsWorkItem.objects.count(), count)
                self.assertFalse(MaintenanceEvent.objects.exists())
