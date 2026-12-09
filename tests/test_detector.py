import pytest

from nullleak.privacy_engine.detector import PIIDetector


@pytest.mark.integration
def test_bundled_model_detects_email() -> None:
    pytest.importorskip("optimum.onnxruntime")
    pytest.importorskip("transformers")
    detector = PIIDetector()
    entities = detector.detect("Please contact me at alexander.person@example.com tomorrow.")
    assert any(entity["label"] == "EMAIL" and entity["text"] == "alexander.person@example.com" for entity in entities)
