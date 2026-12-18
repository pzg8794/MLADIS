"""Versioned visual settings backed by the existing site content and logo storage."""
import json
import re
import struct
import zlib
from uuid import uuid4

from django import forms
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.core.files.storage import default_storage
from django.db import transaction
from django.templatetags.static import static
from django.utils import timezone

from .models import SiteContentBlock, SiteSettings


class BrandConflict(Exception):
    pass


class BrandForm(forms.Form):
    colors = ('primary', 'secondary', 'accent', 'neutral')
    fonts = ('Inter', 'Arial', 'Georgia', 'Trebuchet MS', 'Verdana', 'System')
    assets = ('logo', 'favicon', 'dark')
    revision = forms.CharField()
    block_revision = forms.CharField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for key in self.colors:
            self.fields[key] = forms.RegexField(r'\A#[0-9a-fA-F]{6}\Z')
        for key in ('heading', 'body'):
            self.fields[key] = forms.ChoiceField(choices=[(font, font) for font in self.fonts])
        for key in self.assets:
            self.fields[key] = forms.FileField(required=False, validators=[validate_png])
            self.fields['remove_' + key] = forms.BooleanField(required=False)

    def clean(self):
        data = super().clean()
        for key in self.assets:
            if data.get(key) and data.get('remove_' + key):
                self.add_error(key, 'Choose upload or removal, not both.')
        return data


def validate_png(upload):
    # The browser rasterizes JPEG/PNG/ICO to non-interlaced 8-bit RGB(A).
    invalid = forms.ValidationError('Choose a valid image up to 2048 px and 2 MB.')
    if upload.size > 2 * 1024 * 1024:
        raise invalid
    raw = upload.read()
    upload.seek(0)
    if not raw.startswith(b'\x89PNG\r\n\x1a\n') or raw[8:16] != b'\0\0\0\rIHDR':
        raise invalid
    width, height, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', raw[16:29].ljust(13, b'\0'))
    if not (0 < width <= 2048 and 0 < height <= 2048 and depth == 8 and color in (2, 6)
            and not (compression or filtering or interlace)):
        raise invalid
    pos, data = 8, bytearray()
    while pos + 12 <= len(raw):
        size, kind = struct.unpack('>I4s', raw[pos:pos+8])
        end = pos + 8 + size
        if end + 4 > len(raw) or zlib.crc32(raw[pos+4:end]) != int.from_bytes(raw[end:end+4], 'big'):
            raise invalid
        if kind == b'IDAT':
            data.extend(raw[pos+8:end])
        pos = end + 4
        if kind == b'IEND':
            if size or pos != len(raw):
                raise invalid
            break
    else:
        raise invalid
    stride = 1 + width * (4 if color == 6 else 3)
    decoder = zlib.decompressobj()
    try:
        pixels = decoder.decompress(data, height * stride + 1)
    except zlib.error:
        raise invalid
    if not decoder.eof or len(pixels) != height * stride or max(pixels[::stride]) > 4:
        raise invalid


class SiteBrand:
    key = 'settings-branding-v1'
    defaults = dict(primary='#0D47A1', secondary='#0B2545', accent='#00B894',
                    neutral='#F4F6F8', heading='System', body='Inter')

    def __init__(self):
        self.block = SiteContentBlock.objects.filter(key=self.key).first()
        self.revision = self.block.updated_at.isoformat() if self.block else 'initial'
        self.values = self.defaults.copy()
        self.active = False
        if self.block and self.block.is_active:
            try:
                saved = json.loads(self.block.body)
            except ValueError:
                return
            if not isinstance(saved, dict):
                return
            for key, value in saved.items():
                if not isinstance(value, str):
                    continue
                if ((key in BrandForm.colors and re.fullmatch('#[0-9a-fA-F]{6}', value))
                        or (key in ('heading', 'body') and value in BrandForm.fonts)
                        or (key in ('favicon', 'dark') and re.fullmatch('site/branding/[a-f0-9]{32}.png', value))):
                    self.values[key] = value
            self.active = True

    def snapshot(self, site):
        return {
            'blockRevision': self.revision, 'fonts': BrandForm.fonts,
            'theme': {k: self.values[k] for k in self.defaults},
            'dark': default_storage.url(self.values['dark']) if 'dark' in self.values else '',
            'favicon': default_storage.url(self.values['favicon']) if 'favicon' in self.values else '',
            'fallbackIcon': static('frontend/modern-dashboard/favicon.svg'),
            'fallbackLogo': site.logo_url or static('bookings/brand/mladis-connected-intelligence.png'),
            'uploaded': bool(site.logo),
        }

    @classmethod
    def save(cls, user, data):
        created = []
        try:
            with transaction.atomic():
                # Serialize against other Settings edits before allocating media.
                if not SiteSettings.objects.filter(pk=1, updated_at=data['revision']).update(updated_at=timezone.now()):
                    raise BrandConflict
                site = SiteSettings.current()
                brand = cls()
                if brand.revision != data['block_revision'] or (brand.block and not brand.active):
                    raise BrandConflict
                values = brand.values.copy()
                values.update({k: data[k] for k in cls.defaults})
                for key in BrandForm.assets:
                    if data[key]:
                        name = default_storage.save(f'site/branding/{uuid4().hex}.png', data[key])
                        created.append(name)
                    elif data['remove_' + key]:
                        name = ''
                    else:
                        continue
                    if key == 'logo':
                        site.logo = name
                        site.save(update_fields=['logo', 'updated_at'])
                    elif name:
                        values[key] = name
                    else:
                        values.pop(key, None)
                block = brand.block or SiteContentBlock(key=cls.key, title='Website branding')
                block.body = json.dumps(values, sort_keys=True)
                block.save()
                LogEntry.objects.create(user=user, content_type=ContentType.objects.get_for_model(site),
                                        object_id=str(site.pk), object_repr=str(site), action_flag=CHANGE,
                                        change_message='Updated website branding.')
        except Exception:
            for name in created:
                default_storage.delete(name)
            raise
