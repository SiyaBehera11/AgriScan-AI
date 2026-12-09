import pytest

from ml.config import TrainingConfig


def test_default_training_configuration_is_valid():
    TrainingConfig().validate()


def test_training_splits_must_sum_to_one():
    with pytest.raises(ValueError, match="must sum to 1"):
        TrainingConfig(train_fraction=0.7, validation_fraction=0.2, test_fraction=0.2).validate()
