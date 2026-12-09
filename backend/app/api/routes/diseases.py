from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ...database import get_db
from ...models import DiseaseInfo

router = APIRouter(prefix="/api/diseases", tags=["disease library"])


def serialize_disease(record: DiseaseInfo):
    return {
        "id": record.id,
        "class_name": record.class_name,
        "disease_name": record.disease_name,
        "plant_species": record.plant_species,
        "category": record.category,
        "description": record.description,
        "symptoms": record.symptoms,
        "causes": record.causes,
        "prevention": record.prevention,
        "management": record.management,
        "reference_url": record.reference_url,
    }


@router.get("")
def list_diseases(
    search: str | None = Query(default=None, max_length=120),
    plant: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=80),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(DiseaseInfo).filter(DiseaseInfo.class_name.is_not(None))
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(or_(
            DiseaseInfo.disease_name.ilike(term),
            DiseaseInfo.plant_species.ilike(term),
            DiseaseInfo.category.ilike(term),
            DiseaseInfo.description.ilike(term),
            DiseaseInfo.symptoms.ilike(term),
            DiseaseInfo.causes.ilike(term),
        ))
    if plant:
        query = query.filter(DiseaseInfo.plant_species == plant)
    if category:
        query = query.filter(DiseaseInfo.category == category)
    total = query.count()
    records = query.order_by(DiseaseInfo.plant_species.asc(), DiseaseInfo.disease_name.asc()) \
        .offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [serialize_disease(record) for record in records],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
        "plants": [row[0] for row in db.query(DiseaseInfo.plant_species).filter(DiseaseInfo.class_name.is_not(None)).distinct().order_by(DiseaseInfo.plant_species).all()],
    }


@router.get("/{disease_id}")
def get_disease(disease_id: int, db: Session = Depends(get_db)):
    record = db.get(DiseaseInfo, disease_id)
    if record is None or record.class_name is None:
        raise HTTPException(status_code=404, detail="Disease entry not found")
    return serialize_disease(record)
