from io import BytesIO
from uuid import uuid4

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, features


def make_avif(source):
    """Return a smaller AVIF for a static photo, or keep the original alone."""
    if not features.check("avif"):
        return None

    with Image.open(source) as image:
        if image.format not in ("JPEG", "PNG") or getattr(image, "is_animated", False):
            return None
        output = BytesIO()
        ImageOps.exif_transpose(image).save(output, "AVIF", quality=70)

    if output.tell() >= source.size:
        return None
    return ContentFile(output.getvalue(), name=f"{uuid4().hex}.avif")
