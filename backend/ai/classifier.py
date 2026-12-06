"""
backend/ai/classifier.py
────────────────────────
Modular AI classification service wrapping the existing EfficientNet-B0 ONNX engine.
Provides:
  - Abstract BaseEwasteClassifier interface (YOLO-ready extension point for future object detection).
  - Real ONNX inference via backend.inference.EwasteInferenceEngine.
  - Honest manual-fallback response if model weights are missing (never fabricates predictions).
  - Never exposes internal host filesystem paths.
"""

from abc import ABC, abstractmethod
import io
import logging
from typing import Optional

from PIL import Image

from config import DEFAULT_CONFIDENCE_THRESHOLD
from src.utils.class_loader import get_class_names
from src.guidance.engine import get_guidance

logger = logging.getLogger("ecoscan.ai")


class BaseEwasteClassifier(ABC):
    """Abstract interface for e-waste vision models (EfficientNet, future YOLO detector)."""

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if model weights are loaded and ready for inference."""

    @abstractmethod
    def classify(
        self,
        image_bytes: bytes,
        threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
        user_lat: Optional[float] = None,
        user_lon: Optional[float] = None,
        center_crop_fraction: float = 1.0,
    ) -> dict:
        """Execute image validation + inference and return structured prediction payload."""


class EfficientNetONNXClassifier(BaseEwasteClassifier):
    """Production EfficientNet-B0 ONNX classifier reusing backend.inference."""

    def __init__(self):
        self._engine = None
        self._load_error: Optional[str] = None
        self._try_load()

    def _try_load(self) -> None:
        try:
            from backend.inference import get_inference_engine

            self._engine = get_inference_engine()
            self._load_error = None
        except FileNotFoundError:
            self._engine = None
            self._load_error = "Model weights file is not currently available on this host."
            logger.warning("ONNX weights missing; falling back to manual category selection mode.")
        except Exception as exc:
            self._engine = None
            self._load_error = "AI inference runtime could not be initialized."
            logger.exception("Failed to initialize ONNX inference engine: %s", exc)

    def is_available(self) -> bool:
        if self._engine is None:
            self._try_load()
        return self._engine is not None

    def classify(
        self,
        image_bytes: bytes,
        threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
        user_lat: Optional[float] = None,
        user_lon: Optional[float] = None,
        center_crop_fraction: float = 1.0,
    ) -> dict:
        if not self.is_available():
            try:
                with Image.open(io.BytesIO(image_bytes)) as image:
                    image.verify()
            except Exception as exc:
                raise ValueError("Uploaded file is not a valid image.") from exc

            # Honest manual-category fallback when weights are missing (never fabricated AI scores)
            classes = get_class_names()
            fallback_guidance = get_guidance("other", confidence=0.0, threshold=threshold)
            return {
                "success": True,
                "model_available": False,
                "manual_fallback_only": True,
                "fallback_reason": self._load_error or "Model weights unavailable. Please select the category manually.",
                "prediction": "other",
                "category": "other",
                "display_label": "manual_selection_required",
                "requires_manual_selection": True,
                "calibrated_confidence": 0.0,
                "confidence": 0.0,
                "threshold": round(float(threshold), 4),
                "is_confident": False,
                "top_3": [],
                "guidance": fallback_guidance,
                "available_categories": classes,
                "nearest_recyclers": [],
                "latency_ms": {"preprocess": 0.0, "inference": 0.0, "total": 0.0},
                "model_info": {
                    "architecture": "manual_fallback",
                    "execution_provider": "none",
                },
            }

        res = self._engine.predict(
            image_bytes=image_bytes,
            threshold=threshold,
            user_lat=user_lat,
            user_lon=user_lon,
            center_crop_fraction=center_crop_fraction,
        )
        # Sanitize model_info so only public model identifier is exposed, never OS directory paths
        model_info = dict(res.get("model_info", {}))
        model_info["architecture"] = "efficientnet_b0_onnx"
        res["model_info"] = model_info
        res["success"] = True
        res["model_available"] = True
        res["manual_fallback_only"] = False
        res["category"] = res["prediction"]
        res["confidence"] = res["calibrated_confidence"]
        return res


_GLOBAL_CLASSIFIER: Optional[EfficientNetONNXClassifier] = None


def get_ai_classifier() -> EfficientNetONNXClassifier:
    global _GLOBAL_CLASSIFIER
    if _GLOBAL_CLASSIFIER is None:
        _GLOBAL_CLASSIFIER = EfficientNetONNXClassifier()
    return _GLOBAL_CLASSIFIER
