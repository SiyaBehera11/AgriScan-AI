from io import BytesIO

import pytest
from fastapi import HTTPException
from PIL import Image
from starlette.datastructures import UploadFile

from app.api.routes.health import health
from app.api.routes.prediction import predict_leaf
from app.database import SessionLocal
from app.services.model_predictor import predictor


def png_bytes():
    stream = BytesIO()
    Image.new("RGB", (96, 96), color=(50, 120, 70)).save(stream, format="PNG")
    return stream.getvalue()


def test_health_reports_no_model_before_training():
    predictor.load_if_available()
    response = health()
    assert response["model_available"] is False
    assert response["model_status"] == "not_configured"


def test_prediction_refuses_to_claim_a_result_without_a_trained_model():
    db = SessionLocal()
    try:
        with pytest.raises(HTTPException) as error:
            predict_leaf(UploadFile(filename="leaf.png", file=BytesIO(png_bytes())), db)
        assert error.value.status_code == 503
        assert "trained plant disease model is not available" in error.value.detail
    finally:
        db.close()


def test_prediction_rejects_non_image_bytes_before_model_lookup():
    db = SessionLocal()
    try:
        with pytest.raises(HTTPException) as error:
            predict_leaf(UploadFile(filename="leaf.png", file=BytesIO(b"bad image bytes")), db)
        assert error.value.status_code == 400
    finally:
        db.close()
