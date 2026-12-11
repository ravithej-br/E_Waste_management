"""
tests/test_frontend.py
──────────────────────
Unit tests verifying frontend dependencies, sample loading, and data integrity.
"""

import sys
import io
from pathlib import Path
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.ai.classifier import get_ai_classifier
import backend.geo_service as geo_service
from backend.geo_service import load_recyclers_db, get_nearest_centers


def test_frontend_engine_prediction():
    """Exercise real inference when available and the honest fallback otherwise."""
    img = Image.new("RGB", (224, 224), color=(200, 100, 50))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")

    classifier = get_ai_classifier()
    res = classifier.classify(
        buf.getvalue(),
        threshold=0.65,
        user_lat=12.9716,
        user_lon=77.5946,
    )
    assert "prediction" in res
    assert "category" in res
    assert "guidance" in res
    assert "nearest_recyclers" in res
    if res["model_available"]:
        assert "calibrated_confidence" in res
        assert len(res["top_3"]) == 3
    else:
        assert res["manual_fallback_only"] is True
        assert res["requires_manual_selection"] is True


def test_recyclers_database_is_explicitly_unverified():
    """Keep legacy recycler records out of user-facing results until verified."""
    db = load_recyclers_db()
    centers = db.get("centers", [])
    assert len(centers) >= 8
    for c in centers:
        assert c["verification_status"] == "unverified"
    assert "not been independently verified" in db["_disclaimer"]


def test_nearest_centers_excludes_unverified_records():
    ranked = get_nearest_centers(user_lat=12.9716, user_lon=77.5946, limit=5)
    assert ranked == []


def test_nearest_centers_rank_verified_records_by_distance(monkeypatch):
    monkeypatch.setattr(
        geo_service,
        "_CENTERS",
        [
            {
                "id": "far",
                "name": "Far test record",
                "coordinates": {"lat": 1.0, "lon": 1.0},
                "categories_accepted": ["battery"],
                "verification_status": "verified",
            },
            {
                "id": "near",
                "name": "Near test record",
                "coordinates": {"lat": 0.1, "lon": 0.1},
                "categories_accepted": ["battery"],
                "verification_status": "verified",
            },
        ],
    )

    ranked = get_nearest_centers(user_lat=0, user_lon=0, class_name="battery", limit=2)

    assert [center["id"] for center in ranked] == ["near", "far"]
    assert ranked[0]["distance_km"] < ranked[1]["distance_km"]
