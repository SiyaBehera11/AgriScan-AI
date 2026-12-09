import argparse
import json
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, Subset
from torchvision.datasets import ImageFolder

from .config import DEFAULT_DATA_DIR, DEFAULT_OUTPUT_DIR
from .dataset import indices_from_manifest
from .metrics import calculate_metrics, write_evaluation
from .model import create_model
from .preprocessing import make_evaluation_transform
from .train import run_epoch


def main():
    parser = argparse.ArgumentParser(description="Evaluate a trained AgriScan MobileNetV2 checkpoint on the saved test split")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    config = json.loads((args.model_dir / "model_config.json").read_text(encoding="utf-8"))
    mapping = json.loads((args.model_dir / "class_mapping.json").read_text(encoding="utf-8"))
    manifest = json.loads((args.model_dir / "data_splits.json").read_text(encoding="utf-8"))
    dataset = ImageFolder(str(args.data_dir))
    if dataset.classes != mapping["idx_to_class"]:
        raise ValueError("Dataset class folders/order do not match this model's class_mapping.json")
    indices = indices_from_manifest(dataset, manifest)

    size = config["input_size"]
    eval_transform = make_evaluation_transform(size, config["normalization"]["mean"], config["normalization"]["std"])
    dataset = ImageFolder(str(args.data_dir), transform=eval_transform)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    loader = DataLoader(Subset(dataset, indices["test"]), batch_size=32, shuffle=False,
                        num_workers=0, pin_memory=device.type == "cuda")
    model = create_model(config["num_classes"], pretrained=False).to(device)
    weights = torch.load(args.model_dir / "best_model.pth", map_location=device, weights_only=True)
    model.load_state_dict(weights)
    criterion = nn.CrossEntropyLoss()
    stats, labels, predictions = run_epoch(model, loader, criterion, device)
    results = calculate_metrics(labels, predictions, dataset.classes)
    results["test_loss"] = stats["loss"]
    results["test_accuracy"] = stats["accuracy"]
    write_evaluation(results, dataset.classes, args.model_dir)
    print(f"Test accuracy: {stats['accuracy']:.4f}; macro precision: {results['precision_macro']:.4f}; "
          f"macro recall: {results['recall_macro']:.4f}; macro F1: {results['f1_macro']:.4f}")
    print(f"Evaluation artifacts saved to: {args.model_dir.resolve()}")


if __name__ == "__main__":
    main()
