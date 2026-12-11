import os
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model
from bookings.models import BookableItem, CancellationPolicy, SiteSettings

assert Path("db.sqlite3").resolve().is_relative_to(Path.cwd())
assert os.environ["SECRET_KEY"] == "mladis-isolated-site-assessment"
for slug, name, beds, cap, price in (
    ("mladis-santo-domingo-guest-home", "Synthetic Stay G-101", 3, 7, 100),
    ("mladis-three-bedroom-vacation-home", "Synthetic Stay G-102", 3, 7, 120),
    ("mladis-santo-domingo-vacation-home", "Synthetic Combined Stay", 6, 14, 220),
):
    BookableItem.objects.update_or_create(
        slug=slug,
        defaults=dict(
            name=name, bedrooms=beds, max_guests=cap, starting_price=price,
            is_active=True, short_description="Isolated test inventory",
            image="/static/frontend/modern-dashboard/stays/stay-3br.jpg",
        ),
    )

combined = BookableItem.objects.get(slug="mladis-santo-domingo-vacation-home")
combined.physical_components.set(BookableItem.objects.exclude(pk=combined.pk))
CancellationPolicy.objects.update_or_create(
    slug="site-assessment", defaults=dict(name="Fixture policy", is_default=True)
)
site = SiteSettings.current()
site.contact_email = "host@example.test"
site.request_notifications_email = True
site.save()
users = get_user_model()
users.objects.create_superuser("qa-admin", "admin@example.test", "Local-fixture-583935")
users.objects.create_user("qa-other", "other@example.test", "Local-fixture-583935")
users.objects.create_user("qa-operator", "operator@example.test", "Local-fixture-583935", is_staff=True)
if os.environ.get("MLADIS_SITE_ASSESSMENT_MODE") == "logout":
    for screen in ("desktop", "tablet", "mobile"):
        username = f"qa-logout-{screen}"
        users.objects.create_user(username, f"{username}@example.test", "Local-fixture-583935")
