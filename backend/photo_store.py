"""
backend/photo_store.py
──────────────────────
Opt-in photo staging for pickup verification.
By default, AI classification runs strictly in RAM with zero disk writes.
Only when a user explicitly grants `photo_consent=True` or uploads a pickup photo
is a metadata-stripped, resized JPEG saved safely via UUID filename.
"""

import io
import time
import uuid
from pathlib import Path
from typing import Optional
from PIL import Image, ImageOps

from config import TEMP_PHOTO_DIR, PICKUP_UPLOADS_DIR, TEMP_PHOTO_MAX_AGE_HOURS
from backend.image_validation import validate_image_bytes


def _clean_and_save_jpeg(image_bytes: bytes, dest_dir: Path, prefix: str = "pickup") -> str:
    dest_dir.mkdir(parents=True, exist_ok=True)
    validate_image_bytes(image_bytes)
    with Image.open(io.BytesIO(image_bytes)) as opened_image:
        img = ImageOps.exif_transpose(opened_image).copy()
    if img.mode != "RGB":
        img = img.convert("RGB")
    img.thumbnail((800, 800), Image.Resampling.BILINEAR)

    filename = f"{prefix}_{uuid.uuid4().hex[:12]}.jpg"
    dest_path = dest_dir / filename
    img.save(dest_path, format="JPEG", quality=82, optimize=True)
    return filename


def stage_consented_photo(image_bytes: bytes) -> str:
    """Saves an EXIF-stripped JPEG thumbnail to TEMP_PHOTO_DIR."""
    return _clean_and_save_jpeg(image_bytes, TEMP_PHOTO_DIR, prefix="pickup")


def save_pickup_upload(image_bytes: bytes) -> str:
    """Saves a validated, EXIF-stripped pickup photo to PICKUP_UPLOADS_DIR."""
    return _clean_and_save_jpeg(image_bytes, PICKUP_UPLOADS_DIR, prefix="req")


def resolve_pickup_photo_path(filename: Optional[str]) -> Optional[Path]:
    """Safely locates a staged or uploaded pickup photo without allowing path traversal."""
    if not filename:
        return None
    safe_name = Path(filename).name
    for directory in (PICKUP_UPLOADS_DIR, TEMP_PHOTO_DIR):
        candidate = directory / safe_name
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


def delete_staged_photo(filename: Optional[str]) -> bool:
    """Safely removes a staged/uploaded photo file if it exists."""
    target = resolve_pickup_photo_path(filename)
    if target is not None:
        target.unlink()
        return True
    return False


def purge_expired_photos(max_age_hours: int = TEMP_PHOTO_MAX_AGE_HOURS) -> int:
    """Deletes temporary staged photos older than max_age_hours."""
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
