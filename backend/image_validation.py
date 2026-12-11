import io

from PIL import Image

from config import MAX_IMAGE_PIXELS

SUPPORTED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def validate_image_bytes(image_bytes: bytes) -> None:
    """Validate format, dimensions, and integrity before image decoding."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            if image.format not in SUPPORTED_IMAGE_FORMATS:
                raise ValueError(
                    "Unsupported image format; use JPEG, PNG, or WebP."
                )
            if (
                image.width * image.height
                > MAX_IMAGE_PIXELS
            ):
                raise ValueError(
                    "Image dimensions exceed the "
                    "40-megapixel processing limit."
                )
            image.verify()
    except ValueError:
        raise
    except Exception as exc:
        message = "Corrupt or unreadable image file: " + str(exc)
        raise ValueError(message) from exc
