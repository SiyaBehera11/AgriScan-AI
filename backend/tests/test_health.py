from app.api.routes.health import health


def test_health_reports_api_and_absent_model():
    response = health()
    assert response["status"] == "ok"
    assert response["model_available"] is False
