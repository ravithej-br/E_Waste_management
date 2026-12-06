"""
backend/ai/__init__.py
──────────────────────
Modular AI Vision package for E-Waste identification.
Designed around an abstract detector/classifier interface so future YOLO
multi-object detection can be integrated alongside EfficientNet classification.
"""

from backend.ai.classifier import (
    BaseEwasteClassifier,
    EfficientNetONNXClassifier,
    get_ai_classifier,
)

__all__ = [
    "BaseEwasteClassifier",
    "EfficientNetONNXClassifier",
    "get_ai_classifier",
]
