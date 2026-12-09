import json
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.routes import exports
from app.models import Diagnosis
from app.database import Base


def make_database():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine, Session(engine)


def test_csv_formula_guard_escapes_spreadsheet_expressions():
    assert exports.csv_safe("=1+1").startswith("'=")
    assert exports.csv_safe("  @SUM(A1:A2)").startswith("'  @")
    assert exports.csv_safe("ordinary text") == "ordinary text"


def test_csv_export_stream_contains_saved_database_rows(monkeypatch):
    engine, db = make_database()
    db.add(Diagnosis(image_path="uploads/leaf.png", original_filename="=cmd", plant_species="Tomato", predicted_disease="Early blight", health_status="Diseased", confidence=.9, top_predictions_json="[]", model_version="unit", created_at=datetime(2026, 1, 2)))
    db.commit()
    monkeypatch.setattr(exports, "SessionLocal", lambda: Session(engine))
    try:
        csv_text = "".join(exports._csv_stream(None, None, None, None, "newest"))
        assert "Diagnosis ID" in csv_text and "Early blight" in csv_text
        assert "'=cmd" in csv_text
    finally:
        db.close()
        engine.dispose()


def test_pdf_export_returns_pdf_and_unknown_id_is_404():
    engine, db = make_database()
    diagnosis = Diagnosis(image_path="uploads/missing.png", original_filename="leaf.png", plant_species="Tomato", predicted_disease="Early blight", health_status="Diseased", confidence=.9, top_predictions_json=json.dumps([{"class_name": "Tomato — Early blight", "class_key": "Tomato___Early_blight", "probability": .9}]), model_version="unit", created_at=datetime(2026, 1, 2))
    db.add(diagnosis)
    db.commit()
    try:
        response = exports.export_report(diagnosis.id, db)
        assert response.media_type == "application/pdf"
        assert response.headers["content-disposition"].endswith('agriscan-diagnosis-1.pdf"')
        try:
            exports.export_report(999, db)
            raise AssertionError("missing diagnosis should return 404")
        except HTTPException as error:
            assert error.status_code == 404
    finally:
        db.close()
        engine.dispose()


def test_database_records_survive_a_new_session():
    engine, first = make_database()
    first.add(Diagnosis(image_path="uploads/leaf.png", original_filename="leaf.png", plant_species="Apple", predicted_disease="Healthy", health_status="Healthy", confidence=.99, top_predictions_json="[]", model_version="unit"))
    first.commit()
    record_id = first.query(Diagnosis.id).scalar()
    first.close()
    with Session(engine) as second:
        assert second.get(Diagnosis, record_id).plant_species == "Apple"
    engine.dispose()
