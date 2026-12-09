import json
import logging
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...config import BASE_DIR, MAX_UPLOAD_BYTES, UPLOAD_DIR
from ...database import get_db
from ...models import Diagnosis
from ...schemas import PredictionResponse
from ...services.image_validation import InvalidImage, validate_image_bytes
from ...services.model_predictor import ModelNotReady, predictor

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["diagnosis"])


@router.post("/predict", response_model=PredictionResponse, status_code=status.HTTP_201_CREATED)
def predict_leaf(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        image_bytes = file.file.read(MAX_UPLOAD_BYTES + 1)
        validated = validate_image_bytes(image_bytes, file.filename)
    except InvalidImage as exc:
        code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE if len(image_bytes) > MAX_UPLOAD_BYTES else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unable to read uploaded image")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The uploaded image could not be read.") from exc

    try:
        result = predictor.predict(validated.rgb_image)
    except ModelNotReady as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The trained plant disease model is not available. Configure a trained model before analyzing images.",
        ) from exc
    except Exception as exc:
        logger.exception("Plant image inference failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Image analysis failed.") from exc

    stored_name = f"{uuid4().hex}{validated.extension}"
    image_path = UPLOAD_DIR / stored_name
    relative_path = (Path("uploads") / stored_name).as_posix()
    try:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        image_path.write_bytes(validated.data)
        diagnosis = Diagnosis(
            image_path=relative_path,
            original_filename=validated.safe_original_filename,
            plant_species=result["plant_species"],
            predicted_disease=result["predicted_disease"],
            health_status=result["health_status"],
            confidence=result["confidence"],
            top_predictions_json=json.dumps(result["top_predictions"]),
            model_version=result["model_version"],
        )
        db.add(diagnosis)
        db.flush()
        response_payload = {
            "diagnosis_id": diagnosis.id,
            "plant_species": diagnosis.plant_species,
            "predicted_disease": diagnosis.predicted_disease,
            "health_status": diagnosis.health_status,
            "confidence": diagnosis.confidence,
            "top_predictions": result["top_predictions"],
            "model_version": diagnosis.model_version,
            "created_at": diagnosis.created_at,
        }
        db.commit()
    except (OSError, SQLAlchemyError):
        db.rollback()
        try:
            image_path.unlink(missing_ok=True)
        except OSError:
            logger.exception("Could not remove an image after a failed database write")
        logger.exception("Unable to persist successful diagnosis")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="The diagnosis could not be saved.")

    return response_payload
