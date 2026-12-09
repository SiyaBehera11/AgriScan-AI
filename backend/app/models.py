from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Diagnosis(Base):
    __tablename__ = "diagnoses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    image_path: Mapped[str] = mapped_column(String(500))
    original_filename: Mapped[str] = mapped_column(String(255))
    plant_species: Mapped[str] = mapped_column(String(120))
    predicted_disease: Mapped[str] = mapped_column(String(180))
    health_status: Mapped[str] = mapped_column(String(30))
    confidence: Mapped[float] = mapped_column(Float)
    top_predictions_json: Mapped[str] = mapped_column(Text, default="[]")
    model_version: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DiseaseInfo(Base):
    __tablename__ = "disease_information"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    disease_name: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    class_name: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    plant_species: Mapped[str] = mapped_column(String(120), index=True)
    category: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="")
    symptoms: Mapped[str] = mapped_column(Text, default="")
    causes: Mapped[str] = mapped_column(Text, default="")
    prevention: Mapped[str] = mapped_column(Text, default="")
    management: Mapped[str] = mapped_column(Text, default="")
    reference_url: Mapped[str] = mapped_column(String(500), default="")


class ApplicationSetting(Base):
    __tablename__ = "application_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")
