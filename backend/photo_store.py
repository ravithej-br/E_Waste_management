"""
backend/photo_store.py
──────────────────────
Opt-in temporary photo staging for pickup verification.
By default, EcoScan AI processes images strictly in RAM with zero disk writes.
Only when a user explicitly grants `photo_consent=True` is a stripped, resized
JPEG saved temporarily for the assigned recycler's verification, and purged on
request completion/cancellation.
"""

import io
import time
import uuid
from pathlib import Path
from typing import Optional
from PIL import Image, ImageOps

from config import TEMP_PHOTO_DIR, TEMP_PHOTO_MAX_AGE_HOURS


def stage_consented_photo(image_bytes: bytes) -> str:
    """
    Re-encodes the consented image as a clean RGB JPEG (max 800px) with all
    EXIF metadata (including GPS/device tags) stripped, and saves it to
    TEMP_PHOTO_DIR. Returns the generated filename token.
    """
    TEMP_PHOTO_DIR.mkdir(parents=True, exist_ok=True)

    img = Image.open(io.BytesIO(image_bytes))
    img = ImageOps.exif_transpose(img)
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Resize to a reasonable verification thumbnail while preserving aspect ratio
    img.thumbnail((800, 800), Image.Resampling.BILINEAR)

    filename = f"pickup_{uuid.uuid4().hex[:12]}.jpg"
    dest_path = TEMP_PHOTO_DIR / filename

    # Saving a fresh PIL image strips EXIF/IPTC/XMP metadata automatically
    img.save(dest_path, format="JPEG", quality=82, optimize=True)
    return filename


def delete_staged_photo(filename: Optional[str]) -> bool:
    """Safely removes a staged photo file if it exists inside TEMP_PHOTO_DIR."""
    if not filename:
        return False
    # Prevent path traversal by using only the basename
    safe_name = Path(filename).name
    target = TEMP_PHOTO_DIR / safe_name
    if target.exists() and target.is_file():
        target.unlink()
        return True
    return False


def purge_expired_photos(max_age_hours: int = TEMP_PHOTO_MAX_AGE_HOURS) -> int:
    """Deletes staged photos older than max_age_hours. Returns count deleted."""
    if not TEMP_PHOTO_DIR.exists():
        return 0
    cutoff = time.time() - (max_age_hours * 3600)
    deleted = 0
    for path in TEMP_PHOTO_DIR.glob("pickup_*.jpg"):
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
                deleted += 1
        except OSError:
            pass
    return deleted
