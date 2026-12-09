from fastapi import APIRouter

from ...schemas import HealthResponse
from ...services.model_predictor import predictor

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health():
    return {
        "status": "ok",
        "service": "AgriScan AI API",
        "model_available": predictor.available,
        "model_status": predictor.status,
    }
