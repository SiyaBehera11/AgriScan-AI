from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ...database import get_db
from ...models import Diagnosis
from .history import serialize_diagnosis

router = APIRouter(prefix="/api", tags=["dashboard and analytics"])
HEALTH_STATUSES = ("Healthy", "Diseased", "Inconclusive")


def _status_counts(db: Session):
    counts = {name: 0 for name in HEALTH_STATUSES}
    for name, count in db.query(Diagnosis.health_status, func.count(Diagnosis.id)).group_by(Diagnosis.health_status):
        if name in counts:
            counts[name] = int(count)
    return counts


def _frequency(query, name_column, limit=None):
    query = query.group_by(name_column).order_by(func.count(Diagnosis.id).desc(), name_column.asc())
    if limit is not None:
        query = query.limit(limit)
    return [{"name": name, "count": int(count)} for name, count in query.all()]


@router.get("/dashboard/stats")
def dashboard_stats(db: Session = Depends(get_db)):
    total = int(db.query(func.count(Diagnosis.id)).scalar() or 0)
    statuses = _status_counts(db)
    common_disease = _frequency(
        db.query(Diagnosis.predicted_disease, func.count(Diagnosis.id))
        .filter(Diagnosis.health_status == "Diseased"),
        Diagnosis.predicted_disease,
        limit=1,
    )
    disease_frequency = _frequency(
        db.query(Diagnosis.predicted_disease, func.count(Diagnosis.id))
        .filter(Diagnosis.health_status == "Diseased"),
        Diagnosis.predicted_disease,
        limit=6,
    )
    plant_distribution = _frequency(
        db.query(Diagnosis.plant_species, func.count(Diagnosis.id)),
        Diagnosis.plant_species,
        limit=8,
    )

    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=6)
    activity_records = db.query(Diagnosis.created_at).filter(
        Diagnosis.created_at >= datetime.combine(start, datetime.min.time()),
        Diagnosis.created_at < datetime.combine(today + timedelta(days=1), datetime.min.time()),
    ).all()
    activity_counts = Counter(created_at.date().isoformat() for (created_at,) in activity_records)
    activity = [
        {"date": (start + timedelta(days=offset)).isoformat(), "count": activity_counts.get((start + timedelta(days=offset)).isoformat(), 0)}
        for offset in range(7)
    ]
    recent = db.query(Diagnosis).order_by(Diagnosis.created_at.desc(), Diagnosis.id.desc()).limit(5).all()

    return {
        "total_analyses": total,
        "healthy_count": statuses["Healthy"],
        "diseased_count": statuses["Diseased"],
        "inconclusive_count": statuses["Inconclusive"],
        "most_frequent_disease": common_disease[0] if common_disease else None,
        "health_distribution": [{"name": name, "count": statuses[name]} for name in HEALTH_STATUSES],
        "disease_frequency": disease_frequency,
        "plant_distribution": plant_distribution,
        "diagnosis_activity": activity,
        "recent_diagnoses": [serialize_diagnosis(record) for record in recent],
    }


def _month_sequence(today):
    year, month = today.year, today.month
    result = []
    for _ in range(12):
        result.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            year -= 1
            month = 12
    return list(reversed(result))


@router.get("/analytics")
def analytics(db: Session = Depends(get_db)):
    statuses = _status_counts(db)
    total = sum(statuses.values())
    today = datetime.now(timezone.utc).date()
    months = _month_sequence(today)
    month_start = datetime.strptime(months[0], "%Y-%m").replace(tzinfo=timezone.utc).replace(tzinfo=None)
    weekly_start = today - timedelta(days=today.weekday() + 7 * 7)
    start = min(month_start.date(), weekly_start)
    trend_records = db.query(Diagnosis.created_at).filter(
        Diagnosis.created_at >= datetime.combine(start, datetime.min.time()),
    ).all()
    month_counts = Counter(created_at.strftime("%Y-%m") for (created_at,) in trend_records)
    weekly_mondays = [today - timedelta(days=today.weekday() + 7 * offset) for offset in range(7, -1, -1)]
    week_counts = Counter((created_at.date() - timedelta(days=created_at.weekday())).isoformat() for (created_at,) in trend_records)
    monthly_trend = [{"month": key, "count": month_counts.get(key, 0)} for key in months]
    weekly_trend = [{"week_start": monday.isoformat(), "count": week_counts.get(monday.isoformat(), 0)} for monday in weekly_mondays]

    disease_frequency = _frequency(
        db.query(Diagnosis.predicted_disease, func.count(Diagnosis.id))
        .filter(Diagnosis.health_status == "Diseased"),
        Diagnosis.predicted_disease,
    )
    plant_distribution = _frequency(
        db.query(Diagnosis.plant_species, func.count(Diagnosis.id)),
        Diagnosis.plant_species,
    )
    plant_disease_distribution = [
        {"plant_species": plant, "disease": disease, "count": int(count)}
        for plant, disease, count in db.query(
            Diagnosis.plant_species, Diagnosis.predicted_disease, func.count(Diagnosis.id)
        ).filter(Diagnosis.health_status == "Diseased")
        .group_by(Diagnosis.plant_species, Diagnosis.predicted_disease)
        .order_by(func.count(Diagnosis.id).desc(), Diagnosis.plant_species.asc(), Diagnosis.predicted_disease.asc())
        .limit(100).all()
    ]

    return {
        "total_analyses": total,
        "health_distribution": [{"name": name, "count": statuses[name]} for name in HEALTH_STATUSES],
        "healthy_to_diseased_ratio": (statuses["Healthy"] / statuses["Diseased"]) if statuses["Diseased"] else None,
        "disease_frequency": disease_frequency,
        "plant_distribution": plant_distribution,
        "plant_disease_distribution": plant_disease_distribution,
        "weekly_trend": weekly_trend,
        "monthly_trend": monthly_trend,
    }
