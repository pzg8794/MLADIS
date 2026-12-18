import json
import os
import subprocess
from io import StringIO
from pathlib import Path
from unittest import skipUnless

from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command, CommandError
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import BookableItem, HouseRule, MaintenanceEvent, MaintenanceStatus, StayGalleryImage
from .test_calendar_workspace import calendar_reservation, calendar_stay
from .test_ops_guest_workspace import manager
from .test_signin_contracts import TEST_STORAGES


ROOT = Path(__file__).resolve().parents[2]
BINDINGS = ROOT / "docs/architecture/booking-neuron/ops.properties/bindings.json"


def fixtures():
    user = manager()
    user.user_permissions.add(*Permission.objects.filter(codename__in=[
        "add_bookableitem", "change_bookableitem", "add_bookinginquiry",
        "add_maintenanceevent", "change_maintenanceevent",
    ]))
    units = []
    for row in json.loads(BINDINGS.read_text()):
        item, _ = BookableItem.objects.update_or_create(slug=row["slug"], defaults={
            "name": "Sample " + row["id"], "airbnb_listing_id": row["airbnb_listing_id"],
            "location_label": "Test district", "max_guests": 14 if row["components"] else 7,
            "bedrooms": 6 if row["components"] else 3, "short_description": "Sample",
            "is_active": True, "is_featured": not units, "airbnb_rating": "4.10",
            "review_count": 10 + len(units), "image": "", "airbnb_url": "",
        })
        item.gallery_images.all().delete()
        for number in (1, 2):
            StayGalleryImage.objects.create(item=item, alt_text=f"Photo {number}",
                                            image_url=f"/static/frontend/modern-dashboard/stays/stay-{number+1}br.jpg")
        units.append(item)
    units[2].physical_components.set(units[:2])
    MaintenanceEvent.objects.create(item=units[0], title="Check light", created_by=user, status=MaintenanceStatus.LOGGED, cost_amount=0)
    HouseRule.objects.create(item=units[0], title="Sample rule", description="Sample text")
    calendar_reservation(units[0])
    return user, units


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PropertyWorkspaceTests(TestCase):
    def setUp(self):
        self.user, self.stays = fixtures()
        self.client.force_login(self.user)
        self.url = reverse("bookings:ops-properties")
        self.first = self.stays[0]
        self.edit = self.url + "?editor=edit&stay=" + self.first.slug
        self.data = dict(name="Sample edit", max_guests=7, short_description="Sample",
                         version=self.first.updated_at.isoformat(), is_active="on")

    def test_permissions_and_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get(self.url).status_code, 302)
        client.force_login(self.user)
        self.assertEqual(client.post(self.edit, self.data).status_code, 403)
        self.user.user_permissions.clear()
        for url in (self.edit, self.url + "?editor=new"):
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url, self.data).status_code, 403)

    def test_editor_preserves_binding_and_rejects_stale_edit(self):
        item = self.stays[-1]
        url = self.url + "?editor=edit&stay=" + item.slug
        data = dict(self.data, slug="changed", airbnb_listing_id="changed", airbnb_rating=0,
                    version=item.updated_at.isoformat(), cover=item.gallery_images.last().pk)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.name, "Sample edit")
        self.assertNotEqual(item.slug, "changed")
        self.assertEqual(item.image, "/static/frontend/modern-dashboard/stays/stay-3br.jpg")
        self.assertEqual(item.review_count, 12)
        self.assertEqual(item.physical_components.count(), 2)
        self.assertContains(self.client.post(url, data), "property changed", status_code=422)

    def test_create_draft_validate_and_publish(self):
        url = self.url + "?editor=new"
        data = dict(name="Studio", slug="studio", short_description="Test", image="http://example.test/x")
        self.assertEqual(self.client.post(url, data).status_code, 422)
        data.pop("image")
        self.assertEqual(self.client.post(url, dict(data, is_active="on")).status_code, 422)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertFalse(BookableItem.objects.get(slug="studio").is_active)
        self.assertEqual(self.client.post(url, data).status_code, 422)
        self.assertContains(self.client.get(self.url, {"tab": "draft"}), "Studio")

    def test_filtered_listing_and_detail(self):
        stay = self.first
        calendar_reservation(stay, is_admin_test=True)
        response = self.client.get(self.url, dict(tab="maintenance", stay=stay.slug,
                                                 search=stay.airbnb_listing_id, panel="reservations"))
        self.assertContains(response, "Check light")
        self.assertContains(response, "Sample rule")
        self.assertContains(response, stay.get_absolute_url())
        self.assertContains(response, f"/ops/calendar/?item={stay.pk}")
        self.assertEqual(len(response.context["linked"]), 1)
        self.assertEqual(len(response.context["cards"]), 1)
        for i in range(14):
            calendar_stay("page-" + str(i))
        page = self.client.get(self.url, dict(search="calendar-qa-page-", page=2))
        self.assertEqual(len(page.context["cards"]), 2)

    def test_registry_preserves_independent_composite_and_rejects_drift(self):
        out = StringIO()
        call_command("export_property_registry", str(BINDINGS), stdout=out)
        data = json.loads(out.getvalue())
        self.assertEqual(len(data), 3)
        combined = data["G-101-G-102"]
        self.assertEqual(combined["prepared"]["review_count"], 12)
        self.assertEqual(combined["mined"]["inventory"], ["G-101", "G-102"])
        self.assertNotIn(".jpg", out.getvalue())
        self.stays[-1].physical_components.remove(self.first)
        with self.assertRaises(CommandError):
            call_command("export_property_registry", str(BINDINGS), stdout=out)
        self.stays[-1].physical_components.add(self.first)
        BookableItem.objects.filter(pk=self.first.pk).update(airbnb_listing_id="wrong")
        with self.assertRaises(CommandError):
            call_command("export_property_registry", str(BINDINGS), stdout=out)


@skipUnless(os.environ.get("QA_OUTPUT"), "Isolated property browser only")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PropertiesBrowser(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_workspace(self):
        fixtures()
        for i in range(15):
            calendar_stay("paging-" + str(i))
        subprocess.run([os.environ["QA_NODE"], str(ROOT / "frontend/tests/properties-workspace.test.cjs"),
                        os.environ["QA_OUTPUT"]], env={**os.environ, "QA_ORIGIN": self.live_server_url},
                       check=True, timeout=140)
        self.assertEqual(BookableItem.objects.filter(slug__startswith="test-created-", is_active=False).count(), 3)
