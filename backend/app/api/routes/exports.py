import csv
import io
import json
import logging
from datetime import date, datetime, time, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ...database import SessionLocal, get_db
from ...models import Diagnosis, DiseaseInfo
from ...services.report_generator import create_diagnosis_pdf
from .history import _image_path, _top_predictions

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["exports"])


def csv_safe(value) -> str:
    text = "" if value is None else str(value)
    if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def _filtered_query(db: Session, search, health_status, date_from, date_to):
    query = db.query(Diagnosis)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(or_(Diagnosis.plant_species.ilike(term), Diagnosis.predicted_disease.ilike(term)))
    if health_status:
        query = query.filter(Diagnosis.health_status == health_status)
    if date_from:
        query = query.filter(Diagnosis.created_at >= datetime.combine(date_from, time.min))
    if date_to:
        query = query.filter(Diagnosis.created_at < datetime.combine(date_to + timedelta(days=1), time.min))
    return query


def _csv_stream(search, health_status, date_from, date_to, sort):
    output = io.StringIO(newline="")
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(["Diagnosis ID", "Image filename", "Plant species", "Prediction", "Health status", "Confidence (%)", "Top predictions (JSON)", "Created at (UTC)", "Model version"])
    yield output.getvalue()
    output.seek(0); output.truncate(0)
    db = SessionLocal()
    try:
        query = _filtered_query(db, search, health_status, date_from, date_to)
        ordering = Diagnosis.created_at.asc() if sort == "oldest" else Diagnosis.created_at.desc()
        records = query.order_by(ordering, Diagnosis.id.asc() if sort == "oldest" else Diagnosis.id.desc()).yield_per(250)
        for record in records:
            writer.writerow([csv_safe(record.id), csv_safe(record.original_filename), csv_safe(record.plant_species), csv_safe(record.predicted_disease), csv_safe(record.health_status), f"{record.confidence * 100:.1f}", csv_safe(json.dumps(_top_predictions(record), ensure_ascii=False)), csv_safe(record.created_at.isoformat() + "Z"), csv_safe(record.model_version)])
            yield output.getvalue()
            output.seek(0); output.truncate(0)
    finally:
        db.close()


@router.get("/export/csv")
def export_csv(
    search: str | None = Query(default=None, max_length=120),
    health_status: Literal["Healthy", "Diseased", "Inconclusive"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    sort: Literal["newest", "oldest"] = "newest",
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from must be on or before date_to")
    return StreamingResponse(_csv_stream(search, health_status, date_from, date_to, sort), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="agriscan-history.csv"'})


@router.get("/report/{diagnosis_id}")
def export_report(diagnosis_id: int, db: Session = Depends(get_db)):
    record = db.get(Diagnosis, diagnosis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Diagnosis not found")
    predictions = _top_predictions(record)
    class_key = predictions[0].get("class_key") if predictions and isinstance(predictions[0], dict) else None
    disease = db.query(DiseaseInfo).filter(DiseaseInfo.class_name == class_key).first() if class_key else None
    image_path = _image_path(record.image_path)
    if image_path is not None and not image_path.is_file():
        image_path = None
    try:
        content = create_diagnosis_pdf(record, predictions, disease, image_path)
    except Exception as exc:
        logger.exception("Unable to create diagnosis PDF")
        raise HTTPException(status_code=500, detail="The diagnosis report could not be created") from exc
    return StreamingResponse(iter([content]), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="agriscan-diagnosis-{diagnosis_id}.pdf"'})
