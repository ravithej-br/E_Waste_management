"""
backend/ai/router.py
────────────────────
FastAPI APIRouter for AI E-Waste Identification & Scan Persistence:
  - POST  /api/ai/predict                : Image upload validation + EfficientNet ONNX classification + DB guidance
  - GET   /api/ai/scans/my               : Authenticated user's saved scan history
  - PATCH /api/ai/scans/{scan_id}/correct: Manual category correction with refreshed disposal guidance
"""

import json
import logging
import uuid
from pathlib import Path
from typing import Optional, List
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from config import (
    ALLOWED_EXTENSIONS,
    ALLOWED_MIME_TYPES,
    DEFAULT_CONFIDENCE_THRESHOLD,
    MAX_UPLOAD_SIZE_MB,
)
from backend.ai.classifier import get_ai_classifier
from backend.auth.dependencies import get_current_user, get_current_user_optional
from backend.db.base import get_db
from backend.db.models import User, WasteCategory, WasteItem
from backend.photo_store import stage_consented_photo
from src.guidance.engine import get_guidance
from src.utils.class_loader import get_class_names

ai_router = APIRouter(prefix="/api/ai", tags=["AI Classification"])
logger = logging.getLogger("ecoscan.ai.router")


class ScanCorrectionRequest(BaseModel):
    corrected_category: str = Field(..., min_length=2, max_length=64)
    notes: Optional[str] = Field(None, max_length=500)


def _merge_category_guidance(category_slug: str, base_guidance: dict, db: Session, is_confident: bool) -> tuple[dict, List[str]]:
    """
    Combines calibrated engine guidance with database-managed WasteCategory details
    so any admin updates to guidance immediately appear in AI responses.
    """
    cat_row = (
        db.query(WasteCategory)
        .filter(WasteCategory.slug == category_slug, WasteCategory.is_active.is_(True))
        .first()
    )
    if not cat_row:
        summary_steps = (
            base_guidance.get("safe_handling", [])
            if is_confident
            else base_guidance.get("retake_tips", [])
        )
        if is_confident and base_guidance.get("disposal_method"):
            summary_steps = list(summary_steps) + [base_guidance["disposal_method"]]
        return base_guidance, summary_steps

    merged = dict(base_guidance)
    if is_confident:
        merged["display_name"] = cat_row.display_name
        merged["hazard_level"] = cat_row.hazard_level
        merged["toxic_compounds"] = cat_row.toxic_compounds or merged.get("toxic_compounds", [])
        merged["safe_handling"] = cat_row.safe_handling or merged.get("safe_handling", [])
        merged["storage_tips"] = cat_row.storage_tips or merged.get("storage_tips", [])
        merged["disposal_method"] = cat_row.disposal_method or merged.get("disposal_method", "")
        merged["extra_care_notes"] = cat_row.extra_care_notes or merged.get("extra_care_notes", "")
        merged["source_reference"] = cat_row.source_reference or merged.get("source_reference", "")
        summary_steps = list(merged.get("safe_handling", []))
        if merged.get("disposal_method"):
            summary_steps.append(merged["disposal_method"])
    else:
        summary_steps = list(merged.get("retake_tips", []))

    return merged, summary_steps


@ai_router.post(
    "/predict",
    summary="Classify uploaded e-waste image using EfficientNet-B0 ONNX model",
)
async def predict_ewaste(
    request: Request,
    file: UploadFile = File(..., description="E-waste image file (JPG, PNG, WebP <= 10MB)"),
    threshold: float = Query(
        DEFAULT_CONFIDENCE_THRESHOLD,
        ge=0.0,
        le=1.0,
        description="Confidence threshold cutoff (default 0.65)",
    ),
    user_lat: Optional[float] = Query(None, ge=-90.0, le=90.0, description="Optional user GPS latitude"),
    user_lon: Optional[float] = Query(None, ge=-180.0, le=180.0, description="Optional user GPS longitude"),
    center_crop_fraction: float = Query(
        1.0,
        ge=0.3,
        le=1.0,
        description="Optional center-crop fraction for wide phone images",
    ),
    photo_consent: bool = Query(False, description="Opt-in to stage photo for pickup verification"),
    save_scan: bool = Query(True, description="Persist scan metadata if authenticated"),
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    if (user_lat is None) != (user_lon is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide both user_lat and user_lon, or omit both.",
        )

    filename = file.filename or "upload.jpg"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file extension '{ext}'. Allowed extensions: {sorted(ALLOWED_EXTENSIONS)}",
        )

    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type and content_type not in ALLOWED_MIME_TYPES and content_type != "application/octet-stream":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported MIME type '{content_type}'. Allowed types: JPG, PNG, WebP.",
        )

    max_bytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    image_bytes = await file.read(max_bytes + 1)
    if len(image_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded image file is empty.")
    if len(image_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds the {MAX_UPLOAD_SIZE_MB} MB upload limit.",
        )

    classifier = get_ai_classifier()
    try:
        result = classifier.classify(
            image_bytes=image_bytes,
            threshold=threshold,
            user_lat=user_lat,
            user_lon=user_lon,
            center_crop_fraction=center_crop_fraction,
        )
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupt image file: {str(ve)}",
        )
    except Exception:
        logger.exception("AI image classification failed.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image classification failed due to an internal processing error.",
        )

    staged_filename = None
    if photo_consent:
        try:
            staged_filename = stage_consented_photo(image_bytes)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Could not securely stage the consented photo for pickup verification.",
            ) from exc

    cat_slug = result["category"]
    merged_guidance, summary_steps = _merge_category_guidance(
        cat_slug,
        result.get("guidance", {}),
        db,
        bool(result.get("is_confident")),
    )

    scan_id = None
    scan_uuid = str(uuid.uuid4())
    if save_scan and current_user is not None:
        item = WasteItem(
            scan_uuid=scan_uuid,
            user_id=current_user.id,
            predicted_category=cat_slug,
            final_category=cat_slug,
            manual_corrected=False,
            confidence=float(result.get("confidence", 0.0)),
            threshold_used=float(threshold),
            is_confident=bool(result.get("is_confident", False)),
            top_3_json=json.dumps(result.get("top_3", [])),
            image_filename=staged_filename,
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        scan_id = item.id

    # Build clean unified response supporting both prompt format and detailed telemetry
    result["scan_id"] = scan_id
    result["scan_uuid"] = scan_uuid
    result["display_name"] = merged_guidance.get("display_name", cat_slug.replace("_", " ").title())
    result["hazard_level"] = merged_guidance.get("hazard_level", "MODERATE")
    result["guidance_details"] = merged_guidance
    result["guidance"] = summary_steps
    result["guidance_obj"] = merged_guidance
    result["photo_consent"] = bool(photo_consent)
    result["photo_filename"] = staged_filename
    result["available_categories"] = [
        c.slug
        for c in db.query(WasteCategory).filter(WasteCategory.is_active.is_(True)).order_by(WasteCategory.id).all()
    ] or get_class_names()

    return result


@ai_router.get("/scans/my", summary="Get authenticated user's AI classification scans")
def list_my_scans(
    limit: int = Query(30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(WasteItem)
        .filter(WasteItem.user_id == current_user.id)
        .order_by(WasteItem.created_at.desc())
        .limit(limit)
        .all()
    )
    return [item.to_dict() for item in items]


@ai_router.patch("/scans/{scan_id}/correct", summary="Manually correct predicted category for a scan")
def correct_scan_category(
    scan_id: int,
    payload: ScanCorrectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(WasteItem).filter(WasteItem.id == scan_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan record not found.")
    if item.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot modify another user's scan record.")

    normalized_cat = payload.corrected_category.strip().lower()
    valid_db_cats = {c.slug for c in db.query(WasteCategory).filter(WasteCategory.is_active.is_(True)).all()}
    valid_model_cats = set(get_class_names())
    if normalized_cat not in (valid_db_cats | valid_model_cats):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown category '{normalized_cat}'.")

    item.final_category = normalized_cat
    item.manual_corrected = normalized_cat != item.predicted_category
    if payload.notes is not None:
        item.notes = payload.notes
    db.commit()
    db.refresh(item)

    # Fetch authoritative disposal guidance for corrected category
    fallback_slug = normalized_cat if normalized_cat in valid_model_cats else "other"
    base_guidance = get_guidance(fallback_slug, confidence=1.0, threshold=0.0)
    merged_guidance, summary_steps = _merge_category_guidance(normalized_cat, base_guidance, db, True)

    data = item.to_dict()
    data["category"] = normalized_cat
    data["display_name"] = merged_guidance.get("display_name", normalized_cat.replace("_", " ").title())
    data["hazard_level"] = merged_guidance.get("hazard_level", "MODERATE")
    data["guidance"] = summary_steps
    data["guidance_obj"] = merged_guidance
    return data
