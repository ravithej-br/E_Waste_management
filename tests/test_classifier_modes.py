import io

import pytest
import onnxruntime as ort
from PIL import Image

import backend.ai.classifier as classifier_module
import backend.ai.router as ai_router_module
import backend.inference as inference_module
import backend.main as main_module
from config import ONNX_DIR, ONNX_FP32_NAME, ONNX_INT8_NAME


def _image_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (224, 224), color=(100, 150, 200)).save(buffer, format="JPEG")
    return buffer.getvalue()


@pytest.fixture
def unavailable_classifier(monkeypatch):
    def missing_model():
        raise FileNotFoundError("No ONNX artifacts in the test model directory.")

    monkeypatch.setattr(inference_module, "get_inference_engine", missing_model)
    monkeypatch.setattr(classifier_module, "_GLOBAL_CLASSIFIER", None)
    classifier = classifier_module.get_ai_classifier()
    monkeypatch.setattr(ai_router_module, "get_ai_classifier", lambda: classifier)
    monkeypatch.setattr(main_module, "get_ai_classifier", lambda: classifier)
    return classifier


@pytest.mark.parametrize("model_name", [ONNX_INT8_NAME, ONNX_FP32_NAME])
def test_real_onnx_inference_when_artifact_is_available(model_name):
    """Run real inference for each supplied artifact; CI may omit these large files."""
    model_path = ONNX_DIR / model_name
    if not model_path.is_file():
        pytest.skip(f"Optional ONNX artifact is not present: {model_name}")

    engine = inference_module.EwasteInferenceEngine(model_path=model_path)
    result = engine.predict(_image_bytes())

    assert result["prediction"] in engine.class_names
    assert result["model_info"]["name"] == model_name
    assert len(result["top_3"]) == 3


def test_onnx_model_unavailable_is_reported_without_placeholder(tmp_path, monkeypatch):
    monkeypatch.setattr(inference_module, "ONNX_DIR", tmp_path)
    monkeypatch.setattr(inference_module, "ONNX_INT8_NAME", "missing-int8.onnx")
    monkeypatch.setattr(inference_module, "ONNX_FP32_NAME", "missing-fp32.onnx")

    with pytest.raises(FileNotFoundError, match="No ONNX model found"):
        inference_module.EwasteInferenceEngine()


def test_invalid_onnx_model_file_is_rejected(tmp_path):
    invalid_model = tmp_path / "invalid.onnx"
    invalid_model.write_bytes(b"not a valid ONNX protobuf")

    with pytest.raises(ort.capi.onnxruntime_pybind11_state.InvalidProtobuf):
        inference_module.EwasteInferenceEngine(model_path=invalid_model)


def test_health_reports_manual_fallback_and_categories(client, unavailable_classifier):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["model_available"] is False
    assert data["model_loaded"] == "manual_fallback"

    categories = client.get("/classes").json()["classes"]
    assert len(categories) == 7


def test_health_reports_the_loaded_model_state(client):
    classifier = ai_router_module.get_ai_classifier()

    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["model_available"] is classifier.is_available()
    if data["model_available"]:
        assert data["model_loaded"] in {ONNX_INT8_NAME, ONNX_FP32_NAME}
        assert data["execution_provider"] == "CPUExecutionProvider"
    else:
        assert data["model_loaded"] == "manual_fallback"
        assert data["execution_provider"] == "none"


def test_manual_fallback_response_includes_seeded_categories(client, unavailable_classifier):
    response = client.post(
        "/api/ai/predict",
        files={"file": ("sample.jpg", _image_bytes(), "image/jpeg")},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["model_available"] is False
    assert data["manual_fallback_only"] is True
    assert data["requires_manual_selection"] is True
    assert data["prediction"] == data["category"] == "other"
    assert len(data["available_categories"]) == 7


def test_ai_prediction_uses_available_model_or_fallback(client):
    response = client.post(
        "/api/ai/predict",
        files={"file": ("sample.jpg", _image_bytes(), "image/jpeg")},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["category"] in data["available_categories"]
    if data["model_available"]:
        assert data["model_info"]["architecture"] == "efficientnet_b0_onnx"
        assert len(data["top_3"]) == 3
    else:
        assert data["manual_fallback_only"] is True
        assert data["requires_manual_selection"] is True


@pytest.mark.parametrize("endpoint", ["/predict", "/api/ai/predict"])
def test_invalid_image_is_rejected_without_model(client, unavailable_classifier, endpoint):
    response = client.post(
        endpoint,
        files={"file": ("broken.jpg", b"not an image", "image/jpeg")},
    )

    assert response.status_code == 400


def test_image_content_must_match_supported_formats(client, unavailable_classifier):
    buffer = io.BytesIO()
    Image.new("RGB", (224, 224), color=(100, 150, 200)).save(buffer, format="GIF")

    response = client.post(
        "/api/ai/predict",
        files={"file": ("sample.jpg", buffer.getvalue(), "image/jpeg")},
    )

    assert response.status_code == 400
    assert "Unsupported image format" in response.json()["detail"]


@pytest.mark.parametrize(
    ("endpoint", "module"),
    [
        ("/predict", main_module),
        ("/api/ai/predict", ai_router_module),
    ],
)
def test_oversized_upload_is_rejected_before_full_read(client, monkeypatch, endpoint, module):
    monkeypatch.setattr(module, "MAX_UPLOAD_SIZE_MB", 0)

    response = client.post(
        endpoint,
        files={"file": ("sample.jpg", b"oversized", "image/jpeg")},
    )

    assert response.status_code == 413
