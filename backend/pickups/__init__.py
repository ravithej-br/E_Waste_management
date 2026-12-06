"""
backend/pickups/__init__.py
───────────────────────────
Role-based E-Waste Pickup Workflow Package.
"""

from backend.pickups.router import pickups_router
from backend.pickups.service import (
    create_pickup_request,
    accept_pickup_request_atomically,
    schedule_pickup_request,
    mark_request_picked_up,
    complete_pickup_request,
    cancel_pickup_request,
    serialize_pickup,
)
from backend.pickups.geo_lookup import lookup_pin_coordinates, calculate_haversine_distance

__all__ = [
    "pickups_router",
    "create_pickup_request",
    "accept_pickup_request_atomically",
    "schedule_pickup_request",
    "mark_request_picked_up",
    "complete_pickup_request",
    "cancel_pickup_request",
    "serialize_pickup",
    "lookup_pin_coordinates",
    "calculate_haversine_distance",
]
