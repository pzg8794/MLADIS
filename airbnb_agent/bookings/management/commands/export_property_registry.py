"""Read-only export shared with the Properties save publisher."""
import hashlib
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction

from bookings.services import StayListingService


class Command(BaseCommand):
    help = "Export reviewed property bindings from the local STAYS collection as JSON."

    def add_arguments(self, parser):
        parser.add_argument("bindings", type=Path)

    def handle(self, *args, **options):
        return json.dumps(self.records(options["bindings"]), cls=DjangoJSONEncoder, sort_keys=True, indent=2)

    @staticmethod
    @transaction.atomic
    def records(path):
        bindings = json.loads(path.read_text(encoding="utf-8"))
        for key in ("id", "slug", "airbnb_listing_id", "repo"):
            if not bindings or len({row[key] for row in bindings if row[key]}) != len(bindings):
                raise CommandError(f"Missing or repeated {key}")
        slugs = {row["id"]: row["slug"] for row in bindings}
        service = StayListingService()
        stays = service.get_stays().prefetch_related("gallery_images", "physical_components")
        records = {}
        for row in bindings:
            stay = stays.filter(slug=row["slug"]).first()
            if not stay or stay.airbnb_listing_id != row["airbnb_listing_id"] or (
                stays.filter(airbnb_listing_id=row["airbnb_listing_id"]).count() != 1
            ):
                raise CommandError("Unverified listing identity: " + row["id"])
            facts = service.snapshot(stay)
            # Reference changes without publishing free text or signed media URLs.
            content = [stay.short_description, stay.description, stay.marketing_headline,
                       stay.marketing_description, stay.location_label, stay.image, stay.image_alt,
                       [[image.pk, image.image_url, image.alt_text, image.caption, image.sort_order]
                        for image in stay.gallery_images.all() if not image.is_demo]]
            facts["content_sha256"] = hashlib.sha256(json.dumps(content).encode()).hexdigest()
            units = row["components"]
            if any(unit not in slugs or unit == row["id"] for unit in units) or (
                facts["components"] != sorted(slugs[unit] for unit in units)
            ):
                raise CommandError("Unverified inventory: " + row["id"])
            records[row["id"]] = {
                "schema": 1, "feature": "ops.properties.workspace", "id": row["id"],
                "collected": {"collection": "STAYS", "model": "bookings.BookableItem",
                              "slug": stay.slug, "airbnb_listing_id": stay.airbnb_listing_id},
                "prepared": facts,
                "mined": {"kind": "combined" if units else "unit", "inventory": units or [row["id"]]},
            }
        return records
