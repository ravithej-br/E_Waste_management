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
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import MAX_UPLOAD_SIZE_MB, TEMP_PHOTO_DIR
import backend.ai.router as ai_router_module
import backend.main as main_module
from backend.ai.classifier import EfficientNetONNXClassifier
from backend.main import app
from backend.photo_store import delete_staged_photo

client = TestClient(app)


def _make_jpeg_bytes(size=(400, 300), color=(80, 120, 160)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _offline_classifier(monkeypatch):
    classifier = EfficientNetONNXClassifier.__new__(EfficientNetONNXClassifier)
    classifier._engine = None
    classifier._load_error = "Model weights unavailable in test."
    monkeypatch.setattr(classifier, "_try_load", lambda: None)
    return classifier


def test_predict_default_no_photo_consent():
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


def test_predict_with_photo_consent_and_cleanup():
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


def test_predict_uncertain_safeguard():
    """High threshold forces is_confident=False and display_label='uncertain'."""
    img_bytes = _make_jpeg_bytes()
    files = {"file": ("uncertain.jpg", img_bytes, "image/jpeg")}
    res = client.post("/predict?threshold=0.9999", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["is_confident"] is False
    if data["model_available"]:
        assert data["display_label"] == "uncertain"
    else:
        assert data["display_label"] == "manual_selection_required"
        assert data["manual_fallback_only"] is True
    assert data["requires_manual_selection"] is True


def test_predict_center_crop_fraction():
    """Verify center_crop_fraction parameter works without errors."""
    img_bytes = _make_jpeg_bytes(size=(800, 600))
    files = {"file": ("wide_table.jpg", img_bytes, "image/jpeg")}
    res = client.post("/predict?center_crop_fraction=0.65", files=files)
    assert res.status_code == 200
    data = res.json()
    assert "prediction" in data
    assert data["latency_ms"]["inference"] >= 0


def test_health_includes_rate_limit_and_privacy_mode():
    """Verify /health reports rate limit and privacy mode."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert "rate_limit_per_min" in data
    assert data["privacy_mode"] == "in_memory_default_with_opt_in_pickup_consent"


def test_missing_model_uses_honest_fallback_on_both_predict_routes(monkeypatch):
    classifier = _offline_classifier(monkeypatch)
    monkeypatch.setattr(main_module, "get_ai_classifier", lambda: classifier)
    monkeypatch.setattr(ai_router_module, "get_ai_classifier", lambda: classifier)
    files = {"file": ("fallback.jpg", _make_jpeg_bytes(), "image/jpeg")}

    legacy_response = client.post("/predict", files=files)
    api_response = client.post("/api/ai/predict", files=files)

    for response in (legacy_response, api_response):
        assert response.status_code == 200
        data = response.json()
        assert data["model_available"] is False
        assert data["manual_fallback_only"] is True
        assert data["requires_manual_selection"] is True
        assert data["confidence"] == 0.0
        assert data["top_3"] == []


def test_missing_model_fallback_still_rejects_corrupt_image(monkeypatch):
    classifier = _offline_classifier(monkeypatch)
    monkeypatch.setattr(ai_router_module, "get_ai_classifier", lambda: classifier)
    files = {"file": ("corrupt.jpg", b"not an image", "image/jpeg")}

    response = client.post("/api/ai/predict", files=files)

    assert response.status_code == 400
    assert "valid image" in response.json()["detail"].lower()


def test_ai_predict_rejects_oversized_file_and_partial_coordinates():
    oversized_file = {
        "file": (
            "oversized.jpg",
            b"x" * (MAX_UPLOAD_SIZE_MB * 1024 * 1024 + 1),
            "image/jpeg",
        )
    }
    oversized_response = client.post("/api/ai/predict", files=oversized_file)
    assert oversized_response.status_code == 413

    image_file = {"file": ("coordinates.jpg", _make_jpeg_bytes(), "image/jpeg")}
    coordinate_response = client.post(
        "/api/ai/predict?user_lat=12.9",
        files=image_file,
    )
    assert coordinate_response.status_code == 422
