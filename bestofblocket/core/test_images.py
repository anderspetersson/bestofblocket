from io import BytesIO, StringIO
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from .models import Ad


def photo(orientation=1):
    data = BytesIO()
    exif = Image.Exif()
    exif[274] = orientation
    Image.new("RGB", (160, 100), "blue").save(data, "JPEG", exif=exif)
    return SimpleUploadedFile("photo.jpg", data.getvalue(), "image/jpeg")


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class AdImageTests(TestCase):
    def test_pages_offer_smaller_avif_and_keep_original(self):
        ad = Ad.objects.create(title="Car", image=photo(), is_approved=True)
        ad.refresh_from_db()
        for url in ("/", ad.get_absolute_url(), "/search/?q=Car"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'type="image/avif"')
                self.assertContains(response, f'srcset="{ad.image_avif.url}"')
                self.assertContains(response, f'src="{ad.image.url}"')
        self.assertLess(ad.image_avif.size, ad.image.size)
        with ad.image_avif.open() as file, Image.open(file) as image:
            self.assertEqual(image.format, "AVIF")
            self.assertEqual(image.size, (160, 100))
        with ad.image.open() as original:
            self.assertEqual(original.read(), photo().read())

    def test_replace_and_clear_image(self):
        ad = Ad.objects.create(title="Car", image=photo())
        first = ad.image_avif.name
        ad.image = photo(orientation=6)
        ad.save()
        self.assertTrue(ad.image_avif)
        self.assertNotEqual(ad.image_avif.name, first)
        with ad.image_avif.open() as file, Image.open(file) as image:
            self.assertEqual(image.size, (100, 160))
        ad.image = None
        ad.save()
        ad.refresh_from_db()
        self.assertFalse(ad.image_avif)
        self.assertNotContains(self.client.get(ad.get_absolute_url()), "<picture>")

    def test_assigning_an_existing_file_drops_old_variant(self):
        ad = Ad.objects.create(title="Car", image=photo())
        ad.image.save("other.jpg", photo(orientation=6))
        ad.refresh_from_db()
        self.assertFalse(ad.image_avif)
        self.assertContains(self.client.get(ad.get_absolute_url()), ad.image.url)

    def test_text_edit_does_not_reopen_image(self):
        ad = Ad.objects.create(title="Car", image=photo())
        first = ad.image_avif.name
        ad.refresh_from_db()
        with patch.object(ad.image.storage, "open") as storage_open:
            ad.text = "New description"
            ad.save()
            storage_open.assert_not_called()
        self.assertEqual(ad.image_avif.name, first)

    def test_encoding_error_does_not_keep_stale_variant(self):
        ad = Ad.objects.create(title="Car", image=photo())
        ad.image = photo(orientation=6)
        with (
            patch("bestofblocket.core.models.make_avif", side_effect=OSError),
            self.assertLogs("bestofblocket.core.models", level="ERROR"),
        ):
            ad.save()
        ad.refresh_from_db()
        self.assertFalse(ad.image_avif)
        with ad.image.open() as original:
            self.assertEqual(original.read(), photo(orientation=6).read())

    def test_larger_conversion_keeps_only_the_original(self):
        data = BytesIO()
        Image.new("RGB", (1, 1)).save(data, "PNG")
        ad = Ad.objects.create(
            title="Icon", image=SimpleUploadedFile("icon.png", data.getvalue())
        )
        self.assertFalse(ad.image_avif)
        response = self.client.get(ad.get_absolute_url())
        self.assertContains(response, f'src="{ad.image.url}"')
        self.assertNotContains(response, 'type="image/avif"')

    def test_backfill_skips_missing_files_and_preserves_existing_urls(self):
        ad = Ad(title="Car", slug="legacy-url")
        ad.image.save("car.jpg", photo(), save=False)
        Ad.objects.bulk_create([ad, Ad(title="Missing", image="missing.jpg")])
        call_command("backfill_avif", stdout=StringIO(), stderr=StringIO())
        ad.refresh_from_db()
        self.assertTrue(ad.image_avif)
        self.assertEqual(ad.slug, "legacy-url")
        first = ad.image_avif.name
        call_command("backfill_avif", stdout=StringIO(), stderr=StringIO())
        ad.refresh_from_db()
        self.assertEqual(ad.image_avif.name, first)
