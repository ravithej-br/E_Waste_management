"""
backend/pickups/geo_lookup.py
─────────────────────────────
Zero-cost, offline-first geocoding lookup and distance computation
for Bengaluru PIN codes and major industrial/residential localities.
"""

import math
from typing import Optional, Tuple

# Curated reference table for Bengaluru postal codes with centroid GPS coordinates
BENGALURU_PIN_CENTROIDS = {
    "560001": (12.9716, 77.5946, "Central Bengaluru / MG Road / Vidhana Soudha"),
    "560002": (12.9647, 77.5760, "City Market / Chickpet"),
    "560003": (13.0031, 77.5643, "Malleshwaram"),
    "560004": (12.9416, 77.5750, "Basavanagudi"),
    "560008": (12.9733, 77.6200, "Halasuru / Ulsoor"),
    "560010": (12.9901, 77.5525, "Rajajinagar"),
    "560011": (12.9300, 77.5900, "Jayanagar East"),
    "560017": (12.9560, 77.6700, "HAL / Old Airport Road"),
    "560025": (12.9620, 77.6080, "Richmond Town / Shanthi Nagar"),
    "560027": (12.9550, 77.5920, "Sampangirama Nagar"),
    "560034": (12.9352, 77.6245, "Koramangala"),
    "560037": (12.9591, 77.6974, "Marathahalli"),
    "560038": (12.9784, 77.6408, "Indiranagar"),
    "560041": (12.9308, 77.5838, "Jayanagar"),
    "560043": (13.0150, 77.6450, "Kalyan Nagar / Banaswadi"),
    "560058": (13.0329, 77.5274, "Peenya Industrial Area"),
    "560064": (13.1007, 77.5963, "Yelahanka"),
    "560066": (12.9698, 77.7500, "Whitefield"),
    "560068": (12.9026, 77.6212, "Bommanahalli / Madiwala"),
    "560076": (12.8988, 77.6006, "BTM Layout / Bannerghatta"),
    "560078": (12.9073, 77.5855, "JP Nagar"),
    "560085": (12.9255, 77.5468, "Banashankari 3rd Stage"),
    "560092": (13.0358, 77.5970, "Hebbal / Sahakara Nagar"),
    "560094": (13.0290, 77.5750, "Sanjay Nagar / RMV Extn"),
    "560099": (12.8350, 77.6750, "Electronic City Phase 2 / Hebbagodi"),
    "560100": (12.8452, 77.6602, "Electronic City Phase 1"),
    "560102": (12.9121, 77.6446, "HSR Layout"),
    "560103": (12.9260, 77.6762, "Bellandur / Outer Ring Road"),
}

DEFAULT_BENGALURU_COORD = (12.9716, 77.5946, "Central Bengaluru")


def lookup_pin_coordinates(pin: str) -> Tuple[float, float, str]:
    """
    Returns (latitude, longitude, locality_name) for a 6-digit postal PIN code.
    Defaults to Central Bengaluru if code is unindexed.
    """
    cleaned = str(pin).strip()
    if cleaned in BENGALURU_PIN_CENTROIDS:
        return BENGALURU_PIN_CENTROIDS[cleaned]
    return DEFAULT_BENGALURU_COORD


def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculates great-circle distance between two GPS coordinates in kilometers.
    """
    R = 6371.0  # Earth radius in km
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 2)
