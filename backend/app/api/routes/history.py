import json
import logging
import os
import re
from datetime import date, datetime, time, timedelta
from pathlib import Path, PurePosixPath
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...config import UPLOAD_DIR
from ...database import get_db
from ...models import Diagnosis

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/history", tags=["diagnosis history"])


def _top_predictions(record: Diagnosis):
    try:
        value = json.loads(record.top_predictions_json)
        return value if isinstance(value, list) else []
    except (TypeError, json.JSONDecodeError):
        return []


def _image_path(relative_path: str) -> Path | None:
    parts = PurePosixPath(relative_path.replace("\\", "/")).parts
    if len(parts) != 2 or parts[0] != "uploads" or not re.fullmatch(r"[0-9a-f]{32}\.(?:jpg|png)", parts[1]):
        return None
    root = UPLOAD_DIR.resolve()
    candidate = (root / parts[1]).resolve()
    if candidate.parent != root:
        return None
    return candidate


def serialize_diagnosis(record: Diagnosis):
    return {
        "id": record.id,
        "image_url": f"/api/history/{record.id}/image",
        "original_filename": record.original_filename,
        "plant_species": record.plant_species,
        "predicted_disease": record.predicted_disease,
        "health_status": record.health_status,
        "confidence": record.confidence,
        "top_predictions": _top_predictions(record),
        "model_version": record.model_version,
        "created_at": record.created_at,
    }


def _delete_records(db: Session, records: list[Diagnosis]):
    moved: list[tuple[Path, Path]] = []
    try:
        for record in records:
            source = _image_path(record.image_path)
            if source is not None and source.is_file():
                tombstone = UPLOAD_DIR / f".deleting-{uuid4().hex}"
                os.replace(source, tombstone)
                moved.append((source, tombstone))
        for record in records:
            db.delete(record)
        db.commit()
    except (OSError, SQLAlchemyError) as exc:
        db.rollback()
        for source, tombstone in reversed(moved):
            try:
                if tombstone.exists():
                    os.replace(tombstone, source)
            except OSError:
                logger.exception("Could not restore an image after a failed diagnosis deletion")
        logger.exception("Unable to delete diagnosis records")
        raise HTTPException(status_code=500, detail="The diagnosis records could not be deleted.") from exc

    for _, tombstone in moved:
        try:
            tombstone.unlink(missing_ok=True)
        except OSError:
            logger.exception("A removed diagnosis image could not be cleaned up")
    return len(records)


@router.get("")
def list_history(
    search: str | None = Query(default=None, max_length=120),
    health_status: Literal["Healthy", "Diseased", "Inconclusive"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    sort: Literal["newest", "oldest"] = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from must be on or before date_to")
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

    total = query.count()
    ordering = Diagnosis.created_at.desc() if sort == "newest" else Diagnosis.created_at.asc()
    records = query.order_by(ordering, Diagnosis.id.desc() if sort == "newest" else Diagnosis.id.asc()) \
        .offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [serialize_diagnosis(record) for record in records],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.get("/{diagnosis_id}/image")
def get_history_image(diagnosis_id: int, db: Session = Depends(get_db)):
    record = db.get(Diagnosis, diagnosis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Diagnosis not found")
    image_path = _image_path(record.image_path)
    if image_path is None or not image_path.is_file():
        raise HTTPException(status_code=404, detail="Diagnosis image not found")
    return FileResponse(image_path)


@router.get("/{diagnosis_id}")
def get_history_detail(diagnosis_id: int, db: Session = Depends(get_db)):
    record = db.get(Diagnosis, diagnosis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Diagnosis not found")
    return serialize_diagnosis(record)


@router.delete("")
def clear_history(db: Session = Depends(get_db)):
    records = db.query(Diagnosis).all()
    return {"deleted_count": _delete_records(db, records)}


@router.delete("/{diagnosis_id}")
def delete_history_record(diagnosis_id: int, db: Session = Depends(get_db)):
    record = db.get(Diagnosis, diagnosis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Diagnosis not found")
    return {"deleted_count": _delete_records(db, [record])}
