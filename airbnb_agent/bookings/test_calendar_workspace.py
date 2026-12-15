import json
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import (
    AvailabilityBlock,
    BookableItem,
    BookingCategory,
    BookingInquiry,
    BookingStatus,
    CalendarFeed,
    CustomerProfile,
    DailyPriceOverride,
    DamageDeposit,
    ReservationPaymentHold,
)
from .services import BookingCalendarService, StayAvailabilityService


def calendar_stay(slug, **extra):
    return BookableItem.objects.create(
        name=f"Synthetic {slug}", slug=f"calendar-qa-{slug}",
        category=BookingCategory.STAY, short_description="Isolated calendar QA",
        starting_price=Decimal("100.00"), is_active=True, **extra,
    )


def calendar_reservation(item, start=date(2038, 6, 10), end=date(2038, 6, 13), **extra):
    return BookingInquiry.objects.create(
        item=item, guest_name="Synthetic calendar guest", email="calendar@example.test",
        check_in=start, check_out=end, status=extra.pop("status", BookingStatus.CONFIRMED),
        **extra,
    )


def calendar_cell(snapshot, day):
    return next(cell for week in snapshot["weeks"] for cell in week if cell["date"] == day)


class CalendarPhysicalInventoryTests(TestCase):
    def setUp(self):
        self.first = calendar_stay("g101")
        self.second = calendar_stay("g102")
        self.combined = calendar_stay("combined")
        self.combined.physical_components.add(self.first, self.second)
        self.service = BookingCalendarService()

    def month(self, item):
        return self.service.build_month(item, date(2038, 6, 1))

    def test_component_reservation_blocks_combined_but_not_sibling(self):
        reservation = calendar_reservation(self.first)
        for item, expected in ((self.first, "booked"), (self.combined, "booked"), (self.second, "available")):
            with self.subTest(item=item.slug):
                snapshot = self.month(item)
                cell = calendar_cell(snapshot, date(2038, 6, 10))
                self.assertEqual(cell["status"], expected)
                self.assertEqual(
                    StayAvailabilityService().is_available(item, date(2038, 6, 10), date(2038, 6, 11)),
                    expected == "available",
                )
                self.assertEqual([row.pk for row in snapshot["reservations"]], [] if expected == "available" else [reservation.pk])

    def test_combined_reservation_blocks_both_components_with_original_identity(self):
        reservation = calendar_reservation(self.combined)
        for item in (self.first, self.second, self.combined):
            snapshot = self.month(item)
            self.assertEqual(calendar_cell(snapshot, date(2038, 6, 12))["status"], "booked")
            self.assertEqual([(row.pk, row.item_id) for row in snapshot["reservations"]], [(reservation.pk, self.combined.pk)])
            self.assertEqual(calendar_cell(snapshot, date(2038, 6, 13))["status"], "available")
            self.assertTrue(StayAvailabilityService().is_available(item, date(2038, 6, 13), date(2038, 6, 14)))

    def test_colliding_source_records_remain_distinct_and_reservations_take_precedence(self):
        first = calendar_reservation(self.first)
        second = calendar_reservation(self.second)
        block = AvailabilityBlock.objects.create(item=self.combined, start_date=date(2038, 6, 10), end_date=date(2038, 6, 10))
        cell = calendar_cell(self.month(self.combined), date(2038, 6, 10))
        self.assertEqual(cell["status"], "booked")
        self.assertEqual({row.pk for row in cell["reservations"]}, {first.pk, second.pk})
        self.assertEqual([row.pk for row in cell["blocks"]], [block.pk])

    def test_only_confirmed_non_admin_test_reservations_are_projected(self):
        for status in BookingStatus.values:
            if status != BookingStatus.CONFIRMED:
                calendar_reservation(self.first, status=status)
        calendar_reservation(self.combined, is_admin_test=True)
        for item in (self.first, self.second, self.combined):
            snapshot = self.month(item)
            self.assertEqual(snapshot["reservations"], [])
            self.assertEqual(calendar_cell(snapshot, date(2038, 6, 10))["status"], "available")

    def test_active_blocks_share_inventory_and_have_inclusive_end_dates(self):
        component = AvailabilityBlock.objects.create(item=self.first, start_date=date(2038, 6, 10), end_date=date(2038, 6, 11))
        combined = AvailabilityBlock.objects.create(item=self.combined, start_date=date(2038, 6, 15), end_date=date(2038, 6, 15))
        AvailabilityBlock.objects.create(item=self.combined, start_date=date(2038, 6, 20), end_date=date(2038, 6, 21), is_active=False)
        for item in (self.first, self.second, self.combined):
            snapshot = self.month(item)
            expected_ids = {combined.pk} | ({component.pk} if item != self.second else set())
            self.assertEqual({row.pk for row in snapshot["blocks"]}, expected_ids)
            for day in (10, 11, 12, 15, 16, 20):
                with self.subTest(item=item.slug, day=day):
                    target = date(2038, 6, day)
                    expected = (day in (10, 11) and item != self.second) or day == 15
                    self.assertEqual(calendar_cell(snapshot, target)["status"], "blocked" if expected else "available")
                    self.assertEqual(StayAvailabilityService().is_available(item, target, target + timedelta(days=1)), not expected)

    def test_price_overrides_remain_product_specific_and_inclusive(self):
        overrides = {}
        for index, item in enumerate((self.first, self.second, self.combined)):
            overrides[item.pk] = DailyPriceOverride.objects.create(
                item=item, start_date=date(2038, 6, 10), end_date=date(2038, 6, 11), nightly_price=150 + index,
            )
        for index, item in enumerate((self.first, self.second, self.combined)):
            snapshot = self.month(item)
            self.assertEqual([row.pk for row in snapshot["price_overrides"]], [overrides[item.pk].pk])
            self.assertEqual(calendar_cell(snapshot, date(2038, 6, 11))["price"], Decimal(150 + index))
            self.assertEqual(calendar_cell(snapshot, date(2038, 6, 12))["price"], Decimal("100.00"))

    def test_visible_grid_boundaries_clip_nights_without_including_checkout(self):
        empty = self.month(self.combined)
        start = empty["weeks"][0][0]["date"]
        end = empty["weeks"][-1][-1]["date"]
        before = calendar_reservation(self.first, start - timedelta(days=2), start)
        crossing = calendar_reservation(self.second, start - timedelta(days=2), start + timedelta(days=1))
        last = calendar_reservation(self.first, end, end + timedelta(days=2))
        after = calendar_reservation(self.second, end + timedelta(days=1), end + timedelta(days=2))
        snapshot = self.month(self.combined)
        self.assertEqual({row.pk for row in snapshot["reservations"]}, {crossing.pk, last.pk})
        self.assertNotIn(before, snapshot["reservations"])
        self.assertNotIn(after, snapshot["reservations"])
        self.assertEqual([row.pk for row in calendar_cell(snapshot, start)["reservations"]], [crossing.pk])
        self.assertEqual([row.pk for row in calendar_cell(snapshot, end)["reservations"]], [last.pk])


class CalendarWorkspaceAPITests(TestCase):
    permission_names = {
        "create_reservation": "add_bookinginquiry",
        "add_block": "add_availabilityblock",
        "delete_block": "delete_availabilityblock",
        "add_price": "add_dailypriceoverride",
        "delete_price": "delete_dailypriceoverride",
    }

    def setUp(self):
        self.user = get_user_model().objects.create_user("calendar-reader", is_staff=True)
        self.client.force_login(self.user)
        self.item = calendar_stay("api")
        self.block_url = reverse("bookings:ops-calendar-blocks-api")
        self.price_url = reverse("bookings:ops-calendar-prices-api")
        self.snapshot_url = reverse("bookings:ops-calendar-api")
        self.data = {"item": self.item.pk, "start_date": "2038-06-10", "end_date": "2038-06-11"}

    def grant(self, *codenames):
        self.user.user_permissions.add(*Permission.objects.filter(content_type__app_label="bookings", codename__in=codenames))

    def mutate(self, url, data, method="post", client=None):
        return getattr(client or self.client, method)(url, data=json.dumps(data), content_type="application/json")

    def snapshot(self, **params):
        response = self.client.get(self.snapshot_url, {"item": self.item.pk, "date": "2038-06-10", **params})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_read_only_staff_snapshot_has_no_mutation_capabilities_or_admin_link(self):
        self.assertEqual(self.snapshot()["permissions"], dict.fromkeys(self.permission_names, False))
        self.assertEqual(self.snapshot()["admin_records_url"], "")

    def test_capabilities_project_each_permission_independently(self):
        for key, codename in self.permission_names.items():
            with self.subTest(permission=codename):
                self.user.user_permissions.clear()
                self.grant(codename)
                self.assertEqual(self.snapshot()["permissions"], {name: name == key for name in self.permission_names})
        self.grant("view_bookableitem")
        self.assertEqual(self.snapshot()["admin_records_url"], reverse("admin:bookings_bookableitem_changelist"))

    def test_staff_without_action_permission_cannot_add_or_delete(self):
        block = AvailabilityBlock.objects.create(item=self.item, start_date=date(2038, 6, 10), end_date=date(2038, 6, 11))
        price = DailyPriceOverride.objects.create(item=self.item, start_date=date(2038, 6, 10), end_date=date(2038, 6, 11), nightly_price=100)
        for url, record in ((self.block_url, block), (self.price_url, price)):
            self.assertEqual(self.mutate(url, {**self.data, "nightly_price": "150.00"}).status_code, 403)
            self.assertEqual(self.mutate(url, {"id": record.pk}, "delete").status_code, 403)
        self.assertEqual(AvailabilityBlock.objects.count(), 1)
        self.assertEqual(DailyPriceOverride.objects.count(), 1)

    def test_add_permission_does_not_grant_delete_or_other_object_actions(self):
        self.grant("add_availabilityblock")
        response = self.mutate(self.block_url, {**self.data, "reason": "Synthetic maintenance"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.mutate(self.block_url, {"id": response.json()["id"]}, "delete").status_code, 403)
        self.assertEqual(self.mutate(self.price_url, {**self.data, "nightly_price": "150.00"}).status_code, 403)

    def test_price_add_permission_does_not_grant_delete_or_block_actions(self):
        self.grant("add_dailypriceoverride")
        response = self.mutate(self.price_url, {**self.data, "nightly_price": "150.00"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.mutate(self.price_url, {"id": response.json()["id"]}, "delete").status_code, 403)
        self.assertEqual(self.mutate(self.block_url, self.data).status_code, 403)

    def test_delete_permission_does_not_grant_add(self):
        self.grant("delete_availabilityblock", "delete_dailypriceoverride")
        for url in (self.block_url, self.price_url):
            self.assertEqual(self.mutate(url, {**self.data, "nightly_price": "150.00"}).status_code, 403)

    def test_authorized_add_and_delete_keep_existing_inclusive_range_semantics(self):
        self.grant(*self.permission_names.values())
        for url, model, extra in ((self.block_url, AvailabilityBlock, {"reason": "Synthetic block"}),
                                  (self.price_url, DailyPriceOverride, {"nightly_price": "0.00"})):
            with self.subTest(model=model.__name__):
                response = self.mutate(url, {**self.data, "end_date": self.data["start_date"], **extra})
                self.assertEqual(response.status_code, 201)
                record_id = response.json()["id"]
                self.assertTrue(model.objects.filter(pk=record_id).exists())
                self.assertEqual(self.mutate(url, {"id": record_id}, "delete").status_code, 200)
                self.assertFalse(model.objects.filter(pk=record_id).exists())
                self.assertEqual(self.mutate(url, {"id": record_id}, "delete").status_code, 404)

    def test_invalid_blocks_and_prices_return_400_without_creating_records(self):
        self.grant("add_availabilityblock", "add_dailypriceoverride")
        inactive = calendar_stay("inactive-api")
        inactive.is_active = False
        inactive.save(update_fields=["is_active"])
        other = BookableItem.objects.create(name="Synthetic service", slug="calendar-qa-service", category=BookingCategory.SERVICE)
        for url in (self.block_url, self.price_url):
            for invalid in ({"end_date": "2038-06-09"}, {"start_date": "not-a-date"}, {"item": inactive.pk}, {"item": other.pk}, {"item": 0}):
                with self.subTest(url=url, invalid=invalid):
                    response = self.mutate(url, {**self.data, "nightly_price": "150.00", **invalid})
                    self.assertEqual(response.status_code, 400)
                    self.assertIn("errors", response.json())
        for price in ("-1", "NaN", "Infinity", "not-money", "1000000.00", "1.001"):
            self.assertEqual(self.mutate(self.price_url, {**self.data, "nightly_price": price}).status_code, 400)
        self.assertFalse(AvailabilityBlock.objects.exists())
        self.assertFalse(DailyPriceOverride.objects.exists())

    def test_malformed_json_and_non_form_types_return_400(self):
        self.grant(*self.permission_names.values())
        bodies = (
            '{', '[]', 'null', '1', 'true', '"text"', '{"item": {}}',
            '{"start_date": []}', '{"id": true}', b'\xff',
            '{"item":' + '9' * 5000 + '}', '[' * 1100 + '0' + ']' * 1100,
        )
        for url in (self.block_url, self.price_url):
            for method in (self.client.post, self.client.delete):
                for body in bodies:
                    with self.subTest(url=url, method=method.__name__, body=body):
                        self.assertEqual(method(url, data=body, content_type="application/json").status_code, 400)
            self.assertEqual(self.mutate(url, {**self.data, "start_date": 123, "nightly_price": 100}).status_code, 400)
        self.assertFalse(AvailabilityBlock.objects.exists())
        self.assertFalse(DailyPriceOverride.objects.exists())

    def test_invalid_form_returns_readable_error_and_field_error_map(self):
        self.grant("add_availabilityblock", "add_dailypriceoverride")
        for url in (self.block_url, self.price_url):
            with self.subTest(url=url):
                response = self.mutate(url, {**self.data, "end_date": "2038-06-09", "nightly_price": "150.00"})
                self.assertEqual(response.status_code, 400)
                payload = response.json()
                self.assertEqual(payload["errors"], {"end_date": ["End date must be on or after start date."]})
                self.assertEqual(payload["error"], "End date: End date must be on or after start date.")
        response = self.mutate(self.price_url, {**self.data, "nightly_price": "-1"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Nightly price:", response.json()["error"])
        self.assertIn(response.json()["errors"]["nightly_price"][0], response.json()["error"])
        self.assertFalse(AvailabilityBlock.objects.exists())
        self.assertFalse(DailyPriceOverride.objects.exists())

    def test_invalid_delete_ids_return_400_not_500(self):
        self.grant("delete_availabilityblock", "delete_dailypriceoverride")
        for url in (self.block_url, self.price_url):
            for record_id in (None, "", "abc", 0, -1, 1.5, "9" * 100, 9223372036854775808):
                with self.subTest(url=url, record_id=record_id):
                    self.assertEqual(self.mutate(url, {"id": record_id}, "delete").status_code, 400)

    def test_csrf_remains_required_for_post_and_delete(self):
        self.grant(*self.permission_names.values())
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)
        for url in (self.block_url, self.price_url):
            for method in ("post", "delete"):
                self.assertEqual(self.mutate(url, {**self.data, "id": 1, "nightly_price": "100"}, method, csrf_client).status_code, 403)
        self.assertFalse(AvailabilityBlock.objects.exists())
        self.assertFalse(DailyPriceOverride.objects.exists())

    def test_combined_events_preserve_source_record_and_item_ids(self):
        combined = calendar_stay("api-combined")
        combined.physical_components.add(self.item)
        reservation = calendar_reservation(combined)
        block = AvailabilityBlock.objects.create(item=combined, start_date=date(2038, 6, 15), end_date=date(2038, 6, 15))
        payload = self.snapshot()
        row = next(row for row in payload["stay_rows"] if row["stay"]["id"] == self.item.pk)
        for record, kind in ((reservation, "reservation"), (block, "block")):
            for events in (payload["events"], row["events"]):
                event = next(event for event in events if event["type"] == kind)
                self.assertEqual((event["id"], event["record_id"], event["item_id"]), (f"{kind}-{record.pk}", record.pk, combined.pk))

    def test_configured_feed_does_not_claim_channel_synchronization(self):
        CalendarFeed.objects.create(item=self.item, airbnb_ical_url="https://example.test/synthetic-calendar.ics", is_active=True)
        payload = self.snapshot()
        stay = next(stay for stay in payload["stays"] if stay["id"] == self.item.pk)
        self.assertTrue(stay["is_configured"])
        self.assertEqual(stay["feed_status"], "Configured (sync not verified)")
        self.assertEqual(payload["summary_cards"][-1]["value"], "Configured (sync not verified)")


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class CalendarReservationPrefillTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("calendar-entry", is_staff=True)
        self.user.user_permissions.add(Permission.objects.get(content_type__app_label="bookings", codename="add_bookinginquiry"))
        self.client.force_login(self.user)
        self.item = calendar_stay("entry")
        self.url = reverse("bookings:ops-reservation-create")

    def fields(self, params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        return response.context["reservation_entry"]["fields"]

    @patch("bookings.views.StaffReservationRequestService.create_from_form")
    def test_get_prefills_only_item_and_iso_dates_without_creating_business_objects(self, create):
        models = (BookingInquiry, CustomerProfile, DamageDeposit, ReservationPaymentHold, AvailabilityBlock, DailyPriceOverride)
        before = {model: model.objects.count() for model in models}
        fields = self.fields({"item": self.item.pk, "check_in": "2038-06-10", "check_out": "2038-06-13",
                              "guest_name": "Query guest", "email": "query@example.test", "phone": "123",
                              "guests": "9", "message": "Query message", "is_admin_test": "1", "status": "confirmed"})
        for field, expected in (("item", str(self.item.pk)), ("check_in", "2038-06-10"), ("check_out", "2038-06-13")):
            self.assertEqual(fields[field]["value"], expected)
        for field in ("guest_name", "email", "phone", "message"):
            self.assertEqual(fields[field]["value"], "")
        self.assertFalse(fields["is_admin_test"]["value"])
        self.assertNotEqual(fields["guests"]["value"], "9")
        create.assert_not_called()
        for model in models:
            self.assertEqual(model.objects.count(), before[model], model.__name__)

    def test_inactive_nonstay_missing_and_malformed_items_are_not_prefilled(self):
        inactive = calendar_stay("inactive-entry")
        inactive.is_active = False
        inactive.save(update_fields=["is_active"])
        other = BookableItem.objects.create(name="Synthetic service", slug="calendar-qa-entry-service", category=BookingCategory.SERVICE)
        for item in (inactive.pk, other.pk, "not-an-id", "9" * 100, 9223372036854775808, 0, -1):
            with self.subTest(item=item):
                self.assertEqual(self.fields({"item": item})["item"]["value"], "")

    def test_non_iso_or_impossible_dates_are_ignored_independently(self):
        for value in ("not-a-date", "2038-02-30", "20380610", "2038-W23-4", "06/10/2038", "2038-06-10T00:00:00"):
            with self.subTest(value=value):
                fields = self.fields({"check_in": value, "check_out": "2038-06-13"})
                self.assertEqual(fields["check_in"]["value"], "")
                self.assertEqual(fields["check_out"]["value"], "2038-06-13")

    def test_prefill_does_not_bypass_inherited_post_validation(self):
        response = self.client.post(f"{self.url}?item={self.item.pk}&check_in=2038-06-10&check_out=2038-06-13", {
            "item": self.item.pk, "guest_name": "Synthetic guest", "email": "guest@example.test",
            "check_in": "2038-06-10", "check_out": "2038-06-09", "guests": "1",
        })
        self.assertEqual(response.status_code, 422)
        self.assertIn("check_out", response.context["form"].errors)
        self.assertEqual(response.context["reservation_entry"]["fields"]["check_out"]["value"], "2038-06-09")
        self.assertFalse(BookingInquiry.objects.exists())

    def test_prefill_still_requires_reservation_add_permission(self):
        self.user.user_permissions.clear()
        self.assertEqual(self.client.get(self.url, {"item": self.item.pk, "check_in": "2038-06-10"}).status_code, 403)
