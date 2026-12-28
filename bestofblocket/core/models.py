import logging

from django.db import models
from PIL import Image

from bestofblocket.core.images import make_avif
from bestofblocket.core.utils import unique_slugify

logger = logging.getLogger(__name__)


class Ad(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True)
    image = models.ImageField(upload_to="blocketimages/", blank=True, null=True)
    image_avif = models.FileField(
        upload_to="blocketimages/avif/", blank=True, editable=False
    )
    generation = models.SmallIntegerField(default=0, null=True, blank=True)
    is_approved = models.BooleanField(default=False)
    text = models.TextField(null=True, blank=True)
    link = models.URLField(null=True, blank=True)

    class Meta:
        ordering = ("-pk",)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return f"/{self.slug}/"

    def create_avif(self):
        variant = make_avif(self.image.file)
        if variant:
            self.image_avif.save(variant.name, variant, save=False)

    def save(
        self,
        *args,
        force_insert=False,
        force_update=False,
        using=None,
        update_fields=None,
    ):
        unique_slugify(self, value=self.title)
        if self.image and not self.image._committed:
            # Only encode a fresh upload. Editing text must not fetch media from R2.
            self.image_avif.name = ""
            try:
                self.create_avif()
            except OSError, ValueError, Image.DecompressionBombError:
                logger.exception("Could not encode AVIF for %s", self.image.name)
            finally:
                self.image.seek(0)
        elif self.image_avif and (
            not self.image
            or Ad.objects.filter(pk=self.pk).exclude(image=self.image.name).exists()
        ):
            # Clearing the image or assigning an existing storage path bypasses upload.
            self.image_avif.name = ""
        super().save()


class Link(models.Model):
    url = models.URLField()

    def __str__(self):
        return self.url
