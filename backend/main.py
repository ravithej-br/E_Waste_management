"""
backend/main.py
───────────────
FastAPI application for the Smart E-Waste Management & Recycling Platform.

Preserves existing inference, health, classes, and Bengaluru recyclers endpoints while
integrating full Role-Based REST APIs (/api/auth, /api/ai, /api/organizations,
/api/pickups, /api/admin, /api/categories, /api/notifications, /api/geo).
"""

import asyncio
import sys
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Query, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import uvicorn

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    CORS_ORIGINS,
    MAX_UPLOAD_SIZE_MB,
    ALLOWED_EXTENSIONS,
    RATE_LIMIT_PER_MIN,
    DEFAULT_CONFIDENCE_THRESHOLD,
)
from src.utils.class_loader import get_class_names
from backend.db.base import engine, SessionLocal
from backend.db.init_db import init_database
from backend.db.seed import seed_waste_categories
from backend.inference import get_inference_engine
from backend.ai.classifier import get_ai_classifier
from backend.ai.router import ai_router
from backend.geo_service import get_nearest_centers
from backend.auth.router import auth_router
from backend.organizations.router import organizations_router, geo_router
from backend.pickups.router import pickups_router
from backend.pickups.service import advance_expired_pickup_dispatches
from backend.admin.router import admin_router, categories_router
from backend.notifications.router import notifications_router
from backend.logging_config import setup_structured_logging
from backend.photo_store import purge_expired_photos, stage_consented_photo
from backend.upload_validation import read_upload_limited

api_logger = setup_structured_logging()


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    """Ensures DB schema and waste category catalog exist on startup."""
    startup_engine = getattr(app_instance.state, "database_engine", None) or engine
    session_factory = getattr(app_instance.state, "session_factory", None) or SessionLocal
    init_database(startup_engine)
    db = session_factory()
    try:
        seed_waste_categories(db)
        db.commit()
    finally:
        db.close()
    photo_purger = getattr(app_instance.state, "photo_purger", None) or purge_expired_photos
    purged_count = photo_purger()
    if purged_count:
        api_logger.info("expired_pickup_photos_purged", extra={"count": purged_count})

    async def dispatch_expiry_worker():
        while True:
            db_session = session_factory()
            try:
                advanced = advance_expired_pickup_dispatches(db_session)
                if advanced:
                    api_logger.info("pickup_dispatch_offers_expired", extra={"count": advanced})
            except Exception:
                db_session.rollback()
                api_logger.exception("pickup_dispatch_expiry_worker_failed")
            finally:
                db_session.close()
            await asyncio.sleep(30)

    worker = asyncio.create_task(dispatch_expiry_worker())
    try:
        yield
    finally:
        worker.cancel()
        try:
            await worker
        except asyncio.CancelledError:
            pass


# ─────────────────────────────────────────────
# RATE LIMITING & APP INITIALIZATION
# ─────────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address, default_limits=[f"{RATE_LIMIT_PER_MIN}/minute"])

app = FastAPI(
    title="Smart E-Waste Management & Recycling Platform API",
    description=(
        "Full-stack REST API for AI-based e-waste classification (EfficientNet-B0 ONNX), "
        "statutory disposal guidance (India E-Waste Rules 2022), location-based recycler discovery, "
        "and role-based collection workflow management."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ─────────────────────────────────────────────
# CORS MIDDLEWARE
# ─────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# ROUTERS
# ─────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(ai_router)
app.include_router(organizations_router)
app.include_router(geo_router)
app.include_router(pickups_router)
app.include_router(admin_router)
app.include_router(categories_router)
app.include_router(notifications_router)

START_TIME = time.time()


# ─────────────────────────────────────────────
# REQUEST TIMING & STRUCTURED LOGGING MIDDLEWARE
# ─────────────────────────────────────────────
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Process-Time-Ms"] = f"{duration_ms:.2f}"
    response.headers["X-Request-ID"] = request_id
    api_logger.info(
        "http_request",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


# ─────────────────────────────────────────────
# LEGACY & CORE PLATFORM ENDPOINTS
# ─────────────────────────────────────────────
@app.get("/", tags=["Info"])
async def root():
    """Root metadata endpoint."""
    return {
        "service": "E-Waste Classification and Recycling Guidance System",
        "version": "1.0.0",
        "team": "CSE Mini-Project, Bengaluru, Karnataka",
        "docs_url": "/docs",
        "endpoints": {
            "health": "/health",
            "predict": "/predict (POST multipart/form-data)",
            "ai_predict": "/api/ai/predict",
            "organizations": "/api/organizations/nearby",
            "pickups": "/api/pickups",
            "admin": "/api/admin/dashboard",
            "recyclers": "/recyclers",
            "classes": "/classes",
        },
        "privacy": "Zero disk persistence by default – images are processed in-memory unless pickup upload consent is provided.",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint confirming engine readiness and uptime."""
    classifier = get_ai_classifier()
    uptime_seconds = round(time.time() - START_TIME, 1)

    model_name = "manual_fallback"
    classes_count = len(get_class_names())
    if classifier.is_available():
        engine_inst = get_inference_engine()
        model_name = engine_inst.model_path.name
        classes_count = len(engine_inst.class_names)

    return {
        "status": "ok",
        "uptime_seconds": uptime_seconds,
        "model_loaded": model_name,
        "model_available": classifier.is_available(),
        "classes_count": classes_count,
        "execution_provider": "CPUExecutionProvider" if classifier.is_available() else "none",
        "rate_limit_per_min": RATE_LIMIT_PER_MIN,
        "privacy_mode": "in_memory_default_with_opt_in_pickup_consent",
    }


@app.get("/classes", tags=["Classes"])
async def list_classes():
    """Returns list of supported e-waste classes and hazard status."""
    class_names = get_class_names()
    hazard_map = {
        "battery": "CRITICAL HAZARD (Lithium/Lead thermal runaway, corrosive electrolyte)",
        "cfl_bulb": "HIGH HAZARD (Toxic mercury vapor, phosphors)",
        "monitor_crt": "HIGH HAZARD (Lead oxide implosion hazard, barium)",
        "pcb": "MODERATE-HIGH HAZARD (Brominated flame retardants, solder lead)",
        "mobile_phone": "MODERATE HAZARD (Contains lithium battery, tantalum, gold)",
        "keyboard": "LOW HAZARD (Thermoplastics, flame retardants, non-hazardous electronic)",
        "other": "UNKNOWN HAZARD (General or unclassified e-waste)",
    }
    return {
        "num_classes": len(class_names),
        "classes": [
            {
                "index": idx,
                "label": name,
                "hazard_level": hazard_map.get(name, "UNKNOWN"),
            }
            for idx, name in enumerate(class_names)
        ],
    }


@app.get("/recyclers", tags=["Recyclers"])
async def list_recyclers(
    class_name: Optional[str] = Query(None, description="Filter by accepted e-waste class"),
    user_lat: Optional[float] = Query(None, description="User latitude (default: Central Bengaluru 12.9716)"),
    user_lon: Optional[float] = Query(None, description="User longitude (default: Central Bengaluru 77.5946)"),
    limit: int = Query(5, ge=1, le=20, description="Maximum number of centers to return"),
):
    """Returns reference Bengaluru e-waste recycling facilities ranked by proximity."""
    centers = get_nearest_centers(
        user_lat=user_lat,
        user_lon=user_lon,
        class_name=class_name,
        limit=limit,
    )
    return {
        "count": len(centers),
        "user_coordinates": {
            "lat": user_lat if user_lat is not None else 12.9716,
            "lon": user_lon if user_lon is not None else 77.5946,
            "is_default": user_lat is None or user_lon is None,
        },
        "filter_class": class_name,
        "centers": centers,
    }


@app.post("/predict", tags=["Inference"])
@limiter.limit(f"{RATE_LIMIT_PER_MIN}/minute")
async def predict(
    request: Request,
    file: UploadFile = File(..., description="E-waste image file (JPG, PNG, WebP <= 10MB)"),
    threshold: float = Query(
        DEFAULT_CONFIDENCE_THRESHOLD,
        ge=0.0,
        le=1.0,
        description="Confidence safeguard cutoff (default 0.65)",
    ),
    user_lat: Optional[float] = Query(None, description="User GPS latitude for recycler ranking"),
    user_lon: Optional[float] = Query(None, description="User GPS longitude for recycler ranking"),
    center_crop_fraction: float = Query(
        1.0,
        ge=0.3,
        le=1.0,
        description="Optional center-crop fraction (e.g. 0.65 for wide phone photos)",
    ),
    photo_consent: bool = Query(
        False,
        description="Explicit opt-in consent to stage a metadata-stripped photo for pickup verification",
    ),
):
    """Classify uploaded e-waste image (legacy compatible endpoint)."""
    filename = file.filename or "upload.jpg"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file extension '{ext}'. Allowed extensions: {list(ALLOWED_EXTENSIONS)}",
        )

    max_bytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    image_bytes = await read_upload_limited(
        file,
        max_bytes,
        "Uploaded file is empty.",
        f"File size exceeds the {MAX_UPLOAD_SIZE_MB} MB upload limit.",
    )

    try:
        result = get_ai_classifier().classify(
            image_bytes=image_bytes,
            threshold=threshold,
            user_lat=user_lat,
            user_lon=user_lon,
            center_crop_fraction=center_crop_fraction,
        )

        staged_filename = None
        if photo_consent:
            staged_filename = stage_consented_photo(image_bytes)

        result["photo_consent"] = bool(photo_consent)
        result["photo_filename"] = staged_filename

        api_logger.info(
            "predict_completed",
            extra={
                "request_id": getattr(request.state, "request_id", "unknown"),
                "prediction": result["display_label"],
                "confidence": result["calibrated_confidence"],
                "is_confident": result["is_confident"],
                "photo_consent": bool(photo_consent),
                "inference_ms": result["latency_ms"]["inference"],
            },
        )

        return JSONResponse(status_code=status.HTTP_200_OK, content=result)
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupt image: {str(ve)}",
        )
    except Exception:
        api_logger.exception("Image classification failed.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image classification failed due to an internal processing error.",
        )


if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
