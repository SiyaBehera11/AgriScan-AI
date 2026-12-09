from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = BACKEND_DIR / "data" / "plantvillage" / "raw" / "color"
DEFAULT_OUTPUT_DIR = BACKEND_DIR / "models" / "plantvillage_mobilenet_v2"


@dataclass(frozen=True)
class TrainingConfig:
    image_size: int = 224
    batch_size: int = 32
    epochs: int = 20
    freeze_epochs: int = 2
    learning_rate: float = 1e-4
    classifier_learning_rate: float = 1e-3
    weight_decay: float = 1e-4
    train_fraction: float = 0.70
    validation_fraction: float = 0.15
    test_fraction: float = 0.15
    seed: int = 42
    num_workers: int = 0
    pretrained_weights: str = "MobileNet_V2_Weights.DEFAULT"

    def validate(self) -> None:
        if self.image_size < 64:
            raise ValueError("image_size must be at least 64 pixels")
        if self.batch_size < 1 or self.epochs < 1:
            raise ValueError("batch_size and epochs must be positive")
        if self.num_workers < 0:
            raise ValueError("num_workers cannot be negative")
        if not 0 <= self.freeze_epochs < self.epochs:
            raise ValueError("freeze_epochs must be non-negative and less than epochs")
        if self.learning_rate <= 0 or self.classifier_learning_rate <= 0 or self.weight_decay < 0:
            raise ValueError("learning rates must be positive and weight_decay cannot be negative")
        ratios = (self.train_fraction, self.validation_fraction, self.test_fraction)
        if any(value <= 0 or value >= 1 for value in ratios):
            raise ValueError("all split fractions must be between zero and one")
        if abs(sum(ratios) - 1.0) > 1e-8:
            raise ValueError("train, validation, and test fractions must sum to 1")
