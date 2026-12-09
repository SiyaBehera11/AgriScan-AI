from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.routes.analytics import analytics, dashboard_stats
from app.api.routes.diseases import list_diseases
from app.api.routes.history import _image_path, list_history
from app.database import Base
from app.disease_catalog import CATALOG, seed_disease_library


def make_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine, Session(engine)


def test_disease_catalog_covers_38_unique_plantvillage_classes_and_seeds_idempotently():
    classes = [item["class_name"] for item in CATALOG]
    assert len(classes) == 38
    assert len(set(classes)) == 38
    assert len({item["disease_name"] for item in CATALOG}) == 38
    assert all(item["symptoms"] and item["causes"] and item["prevention"] and item["management"] for item in CATALOG)

    engine, db = make_session()
    try:
        seed_disease_library(db)
        seed_disease_library(db)
        result = list_diseases(search=None, plant=None, category=None, page=1, page_size=100, db=db)
        assert result["total"] == 38
        assert len(result["items"]) == 38
        assert "Apple" in result["plants"]
    finally:
        db.close()
        engine.dispose()


def test_empty_database_returns_data_driven_empty_dashboard_and_analytics():
    engine, db = make_session()
    try:
        dashboard = dashboard_stats(db)
        charts = analytics(db)
        history = list_history(search=None, health_status=None, date_from=None, date_to=None, sort="newest", page=1, page_size=20, db=db)
        assert dashboard["total_analyses"] == 0
        assert dashboard["recent_diagnoses"] == []
        assert dashboard["most_frequent_disease"] is None
        assert len(dashboard["diagnosis_activity"]) == 7
        assert charts["healthy_to_diseased_ratio"] is None
        assert charts["weekly_trend"] and len(charts["weekly_trend"]) == 8
        assert len(charts["monthly_trend"]) == 12
        assert charts["disease_frequency"] == []
        assert history["items"] == [] and history["total"] == 0
    finally:
        db.close()
        engine.dispose()


def test_history_image_path_rejects_path_traversal_and_non_generated_names():
    assert _image_path("uploads/../../secrets.txt") is None
    assert _image_path("uploads/not-a-uuid.png") is None
