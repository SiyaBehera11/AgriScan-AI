import json
import logging
import re
from pathlib import Path

from PIL import Image

from ..config import CONFIDENCE_THRESHOLD, MODEL_DIR

logger = logging.getLogger(__name__)


class ModelNotReady(RuntimeError):
    pass


class PlantDiseasePredictor:
    """Loads a trained checkpoint once and serves real MobileNetV2 predictions."""

    def __init__(self, model_dir: Path = MODEL_DIR, confidence_threshold: float = CONFIDENCE_THRESHOLD):
        if not 0 <= confidence_threshold <= 1:
            raise ValueError("confidence threshold must be between zero and one")
        self.model_dir = Path(model_dir)
        self.confidence_threshold = confidence_threshold
        self.status = "not_configured"
        self.model = None
        self.transform = None
        self.class_names: list[str] = []
        self.model_version = "unavailable"
        self.device = None
        self._torch = None

    @property
    def available(self) -> bool:
        return self.status == "ready" and self.model is not None

    def load_if_available(self) -> None:
        required_files = ("best_model.pth", "model_config.json", "class_mapping.json")
        if not self.model_dir.is_dir() or any(not (self.model_dir / name).is_file() for name in required_files):
            self.status = "not_configured"
            return

        try:
            import torch
            from ml.model import create_model
            from ml.preprocessing import make_evaluation_transform

            config = json.loads((self.model_dir / "model_config.json").read_text(encoding="utf-8"))
            mapping = json.loads((self.model_dir / "class_mapping.json").read_text(encoding="utf-8"))
            class_names = mapping["idx_to_class"]
            if config.get("architecture") != "mobilenet_v2" or not class_names:
                raise ValueError("Unsupported or empty model metadata")
            if int(config.get("num_classes", -1)) != len(class_names):
                raise ValueError("Model class count does not match its class mapping")
            if mapping.get("class_to_idx") != {name: index for index, name in enumerate(class_names)}:
                raise ValueError("Model class mapping is inconsistent")

            device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            model = create_model(len(class_names), pretrained=False).to(device)
            state_dict = torch.load(self.model_dir / "best_model.pth", map_location=device, weights_only=True)
            model.load_state_dict(state_dict)
            model.eval()
            transform = make_evaluation_transform(
                config["input_size"], config["normalization"]["mean"], config["normalization"]["std"]
            )
        except ModuleNotFoundError:
            self.status = "dependencies_missing"
            return
        except Exception:
            logger.exception("AgriScan model could not be loaded")
            self.status = "load_failed"
            return

        self._torch = torch
        self.model = model
        self.transform = transform
        self.class_names = class_names
        self.model_version = str(config.get("model_version", "unknown"))
        self.device = device
        self.status = "ready"

    def predict(self, image: Image.Image) -> dict:
        if not self.available:
            raise ModelNotReady(self.status)

        tensor = self.transform(image).unsqueeze(0).to(self.device)
        with self._torch.inference_mode():
            probabilities = self._torch.softmax(self.model(tensor), dim=1)[0]
        count = min(3, len(self.class_names))
        values, indices = self._torch.topk(probabilities, k=count)
        top_predictions = [
            {"class_name": self._display_class(self.class_names[index]), "class_key": self.class_names[index], "probability": float(value)}
            for value, index in zip(values.cpu().tolist(), indices.cpu().tolist())
        ]
        confidence = top_predictions[0]["probability"]
        raw_class = self.class_names[indices[0].item()]
        plant, disease = self._split_class(raw_class)

        if confidence < self.confidence_threshold:
            health_status, plant_species, predicted_disease = "Inconclusive", "Uncertain", "Inconclusive"
        elif disease.casefold() == "healthy":
            health_status, plant_species, predicted_disease = "Healthy", plant, "Healthy"
        else:
            health_status, plant_species, predicted_disease = "Diseased", plant, disease

        return {
            "plant_species": plant_species,
            "predicted_disease": predicted_disease,
            "health_status": health_status,
            "confidence": confidence,
            "top_predictions": top_predictions,
            "model_version": self.model_version,
        }

    @staticmethod
    def _split_class(label: str) -> tuple[str, str]:
        parts = label.split("___", maxsplit=1)
        if len(parts) != 2:
            return "Unknown", PlantDiseasePredictor._display_text(label)
        plant_raw, disease_raw = parts
        if disease_raw.casefold().startswith(plant_raw.casefold() + "_"):
            disease_raw = disease_raw[len(plant_raw) + 1:]
        plant = PlantDiseasePredictor._display_text(plant_raw)
        if plant_raw.casefold() == "pepper,_bell":
            plant = "Bell pepper"
        return plant, PlantDiseasePredictor._display_text(disease_raw)

    @staticmethod
    def _display_text(value: str) -> str:
        return re.sub(r"\s+", " ", value.replace("_", " ").replace(",", " ")).strip()

    @staticmethod
    def _display_class(label: str) -> str:
        plant, disease = PlantDiseasePredictor._split_class(label)
        return f"{plant} — {disease}"


predictor = PlantDiseasePredictor()
