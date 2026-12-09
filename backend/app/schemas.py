from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TopPrediction(BaseModel):
    class_name: str
    class_key: str | None = None
    probability: float = Field(ge=0, le=1)


class PredictionResponse(BaseModel):
    diagnosis_id: int
    plant_species: str
    predicted_disease: str
    health_status: Literal["Healthy", "Diseased", "Inconclusive"]
    confidence: float = Field(ge=0, le=1, description="Maximum softmax probability; this is model confidence, not clinical certainty")
    top_predictions: list[TopPrediction]
    model_version: str
    created_at: datetime


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    model_available: bool
    model_status: str
