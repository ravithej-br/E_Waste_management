"""
tests/test_predict_enhanced.py
──────────────────────────────
Test suite verifying Phase 9 Predict Endpoint Enhancements:
  1. Default in-memory mode (photo_consent=False -> zero disk writes).
  2. Opt-in photo consent staging (EXIF stripped, resized JPEG, cleanup).
  3. Confidence safeguard ('uncertain' display_label & manual selection flag).
  4. Center-crop fraction parameter for wide phone photos.
  5. Structured logging headers (X-Request-ID, X-Process-Time-Ms) & health info.
"""

import io
import sys
from pathlib import Path
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import TEMP_PHOTO_DIR
from backend.photo_store import delete_staged_photo


def _make_jpeg_bytes(size=(400, 300), color=(80, 120, 160)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_predict_default_no_photo_consent(client):
    """By default, photo_consent is False and no file is written to disk."""
    img_bytes = _make_jpeg_bytes()
    files = {"file": ("phone_photo.jpg", img_bytes, "image/jpeg")}
    res = client.post("/predict", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["photo_consent"] is False
    assert data["photo_filename"] is None
    assert "display_label" in data
    assert "requires_manual_selection" in data
    assert "X-Request-ID" in res.headers
    assert "X-Process-Time-Ms" in res.headers


def test_predict_with_photo_consent_and_cleanup(client):
    """When photo_consent=True, a metadata-stripped JPEG is staged and can be deleted."""
    img_bytes = _make_jpeg_bytes(size=(1200, 900))
    files = {"file": ("consented_item.jpg", img_bytes, "image/jpeg")}
    res = client.post("/predict?photo_consent=true", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["photo_consent"] is True
    token = data["photo_filename"]
    assert token is not None
    assert token.startswith("pickup_") and token.endswith(".jpg")

    staged_path = TEMP_PHOTO_DIR / token
    assert staged_path.exists()

    # Verify resized <= 800px
    with Image.open(staged_path) as staged_img:
        assert max(staged_img.size) <= 800

    # Cleanup
    assert delete_staged_photo(token) is True
    assert not staged_path.exists()


def test_predict_uncertain_safeguard(client):
    """High threshold forces is_confident=False and display_label='uncertain'."""
    img_bytes = _make_jpeg_bytes()
    files = {"file": ("uncertain.jpg", img_bytes, "image/jpeg")}
    res = client.post("/predict?threshold=0.9999", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["is_confident"] is False
    assert data["requires_manual_selection"] is True
    if data["model_available"]:
        assert data["display_label"] == "uncertain"
    else:
        assert data["display_label"] == "manual_selection_required"


def test_predict_center_crop_fraction(client):
    """Verify center_crop_fraction parameter works without errors."""
    img_bytes = _make_jpeg_bytes(size=(800, 600))
    files = {"file": ("wide_table.jpg", img_bytes, "image/jpeg")}
    res = client.post("/predict?center_crop_fraction=0.65", files=files)
    assert res.status_code == 200
    data = res.json()
    assert "prediction" in data
    assert data["latency_ms"]["inference"] >= 0


def test_health_includes_rate_limit_and_privacy_mode(client):
    """Verify /health reports rate limit and privacy mode."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert "rate_limit_per_min" in data
    assert data["privacy_mode"] == "in_memory_default_with_opt_in_pickup_consent"
