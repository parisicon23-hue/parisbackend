from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def validate_product_image(file):
    if file.size > MAX_UPLOAD_BYTES:
        raise ValidationError("Image must be smaller than 10 MB.")
    try:
        with Image.open(file) as image:
            if image.format not in {"JPEG", "PNG", "WEBP", "AVIF"} or image.width * image.height > 30_000_000:
                raise ValueError()
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        raise ValidationError("Upload a valid JPEG, PNG, WebP or AVIF image under 30 megapixels.") from exc
    finally:
        file.seek(0)


def validate_product_video(file):
    if file.size > 50 * 1024 * 1024:
        raise ValidationError("Video must be smaller than 50 MB.")
    header = file.read(16)
    file.seek(0)
    extension = Path(file.name).suffix.lower()
    if extension == ".mp4" and header[4:8] == b"ftyp":
        return
    if extension == ".webm" and header.startswith(bytes.fromhex("1a45dfa3")):
        return
    raise ValidationError("Upload an MP4 or WebM video.")
