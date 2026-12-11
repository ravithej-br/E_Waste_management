"""
backend/geo_service.py
──────────────────────
Geographic Recycler Lookup & Responsible Geocoding Service.

Combines:
  1. Offline-first Bengaluru PIN & locality centroid lookup.
  2. OpenStreetMap (OSM) Nominatim API with strict rate-limiting (<= 1 req/sec) & 1-hr TTL cache.
  3. Optional Bengaluru recycler reference data, shown only after verification.
  4. Proximity ranking via Haversine great-circle distance.
"""

import asyncio
import sys
import time
import math
import json
import logging
from pathlib import Path
from typing import Optional
import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    NOMINATIM_USER_AGENT,
    NOMINATIM_TIMEOUT,
    NOMINATIM_CACHE_TTL,
)
from backend.pickups.geo_lookup import BENGALURU_PIN_CENTROIDS

logger = logging.getLogger("geo_service")

RECYCLERS_DB_PATH = Path(__file__).resolve().parent / "bengaluru_recyclers.json"

# In-memory TTL caches for Nominatim responses
_NOMINATIM_CACHE: dict[str, tuple[float, list]] = {}
_GEOCODE_CACHE: dict[str, tuple[float, list]] = {}
_LAST_REQUEST_TIMESTAMP = 0.0

DEFAULT_BLR_LAT = 12.9716
DEFAULT_BLR_LON = 77.5946


def load_recyclers_db() -> dict:
    """Loads and returns the full Bengaluru recyclers JSON."""
    if not RECYCLERS_DB_PATH.exists():
        logger.warning(f"Recyclers database not found at {RECYCLERS_DB_PATH}")
        return {"centers": []}
    with open(RECYCLERS_DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


_CENTERS = load_recyclers_db().get("centers", [])


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Computes great-circle distance in kilometers between two GPS coordinates."""
    R = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def build_google_maps_directions_url(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}"


async def query_nominatim(lat: float, lon: float, category: str = "e-waste") -> list[dict]:
    """Queries OpenStreetMap Nominatim API with 1 req/sec rate limit and 1-hr TTL cache."""
    global _LAST_REQUEST_TIMESTAMP
    cache_key = f"{round(lat, 2)}_{round(lon, 2)}_{category}"
    now = time.time()

    if cache_key in _NOMINATIM_CACHE:
        cached_time, cached_data = _NOMINATIM_CACHE[cache_key]
        if now - cached_time < NOMINATIM_CACHE_TTL:
            return cached_data

    elapsed = now - _LAST_REQUEST_TIMESTAMP
    if elapsed < 1.0:
        await asyncio.sleep(1.0 - elapsed)
    _LAST_REQUEST_TIMESTAMP = time.time()

    params = {
        "q": "recycling",
        "format": "json",
        "limit": 5,
        "viewbox": f"{lon-0.15},{lat+0.15},{lon+0.15},{lat-0.15}",
        "bounded": 1,
    }
    headers = {"User-Agent": NOMINATIM_USER_AGENT}

    try:
        async with httpx.AsyncClient(timeout=NOMINATIM_TIMEOUT) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params=params,
                headers=headers,
            )
            if resp.status_code == 200:
                results = resp.json()
                _NOMINATIM_CACHE[cache_key] = (time.time(), results)
                return results
    except Exception as exc:
        logger.warning("Nominatim lookup failed (%s).", type(exc).__name__)

    return []


async def geocode_location(query: str) -> list[dict]:
    """
    Resolves a user-entered PIN code, locality, or address into coordinates.
    Checks offline Bengaluru PIN/locality table FIRST to avoid unnecessary external calls,
    then falls back responsibly to cached/rate-limited Nominatim search.
    """
    global _LAST_REQUEST_TIMESTAMP
    cleaned = (query or "").strip()
    if not cleaned:
        return []

    lowered = cleaned.lower()
    local_matches = []
    for pin, (lat, lon, label) in BENGALURU_PIN_CENTROIDS.items():
        if lowered == pin or lowered in label.lower():
            local_matches.append({
                "display_name": f"{label} (PIN {pin}), Bengaluru, Karnataka",
                "latitude": lat,
                "longitude": lon,
                "pin_code": pin,
                "source": "local_bengaluru_index",
            })
    if local_matches:
        return local_matches[:5]

    now = time.time()
    cache_key = f"geo_{lowered}"
    if cache_key in _GEOCODE_CACHE:
        cached_time, cached_data = _GEOCODE_CACHE[cache_key]
        if now - cached_time < NOMINATIM_CACHE_TTL:
            return cached_data

    elapsed = now - _LAST_REQUEST_TIMESTAMP
    if elapsed < 1.0:
        await asyncio.sleep(1.0 - elapsed)
    _LAST_REQUEST_TIMESTAMP = time.time()

    params = {
        "q": cleaned,
        "format": "json",
        "limit": 5,
        "addressdetails": 1,
    }
    headers = {"User-Agent": NOMINATIM_USER_AGENT}
    try:
        async with httpx.AsyncClient(timeout=NOMINATIM_TIMEOUT) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params=params,
                headers=headers,
            )
            if resp.status_code == 200:
                raw_results = resp.json()
                formatted = [
                    {
                        "display_name": item.get("display_name", cleaned),
                        "latitude": float(item["lat"]),
                        "longitude": float(item["lon"]),
                        "pin_code": (item.get("address") or {}).get("postcode"),
                        "source": "openstreetmap_nominatim",
                    }
                    for item in raw_results
                    if "lat" in item and "lon" in item
                ]
                _GEOCODE_CACHE[cache_key] = (time.time(), formatted)
                return formatted
    except Exception as exc:
        logger.warning("Nominatim geocoding failed (%s).", type(exc).__name__)

    return []


def get_nearest_centers(
    user_lat: Optional[float] = None,
    user_lon: Optional[float] = None,
    class_name: Optional[str] = None,
    limit: int = 3,
) -> list[dict]:
    """Finds and ranks only independently verified recycler reference records."""
    lat = user_lat if user_lat is not None else DEFAULT_BLR_LAT
    lon = user_lon if user_lon is not None else DEFAULT_BLR_LON

    ranked = []
    for center in _CENTERS:
        if center.get("verification_status") != "verified":
            continue
        if class_name and class_name != "other":
            accepted = center.get("categories_accepted", [])
            if class_name not in accepted:
                continue

        c_coords = center["coordinates"]
        dist = haversine_distance_km(lat, lon, c_coords["lat"], c_coords["lon"])

        entry = dict(center)
        entry["distance_km"] = round(dist, 2)
        entry["directions_url"] = build_google_maps_directions_url(c_coords["lat"], c_coords["lon"])
        ranked.append(entry)

    ranked.sort(key=lambda x: x["distance_km"])
    return ranked[:limit]
