from django.core.management.base import BaseCommand, CommandError
from PIL import Image, features

from bestofblocket.core.models import Ad


class Command(BaseCommand):
    help = "Create smaller AVIF alternatives for existing ad images."

    def handle(self, **options):
        if not features.check("avif"):
            raise CommandError("Pillow needs AVIF support to convert images.")
        ads = Ad.objects.filter(image_avif="", image__isnull=False).exclude(image="")
        created = 0
        for ad in ads.only("image", "image_avif").iterator():
            try:
                with ad.image.open():
                    ad.create_avif()
                if not ad.image_avif:
                    continue
            except (OSError, ValueError, Image.DecompressionBombError) as exc:
                self.stderr.write(f"Skipping ad {ad.pk}: {exc}")
                continue

            # Preserve legacy slugs and don't replace a newer upload's variant.
            created += ads.filter(pk=ad.pk, image=ad.image.name).update(
                image_avif=ad.image_avif.name
            )
        self.stdout.write(f"Created {created} AVIF images.")
