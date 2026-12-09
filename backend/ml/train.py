import argparse
import json
import random
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, Subset
from torchvision import transforms
from torchvision.datasets import ImageFolder

from .config import DEFAULT_DATA_DIR, DEFAULT_OUTPUT_DIR, TrainingConfig
from .dataset import build_split_manifest, indices_from_manifest, inspect_dataset, load_group_mapping
from .metrics import calculate_metrics, write_evaluation
from .model import create_model
from .preprocessing import make_evaluation_transform


def parse_args():
    defaults = TrainingConfig()
    parser = argparse.ArgumentParser(description="Train MobileNetV2 on PlantVillage ImageFolder data")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--groups-csv", type=Path, default=None, help="Optional relative_path,group_id CSV to prevent same-leaf split leakage")
    parser.add_argument("--epochs", type=int, default=defaults.epochs)
    parser.add_argument("--freeze-epochs", type=int, default=defaults.freeze_epochs)
    parser.add_argument("--batch-size", type=int, default=defaults.batch_size)
    parser.add_argument("--image-size", type=int, default=defaults.image_size)
    parser.add_argument("--learning-rate", type=float, default=defaults.learning_rate)
    parser.add_argument("--classifier-learning-rate", type=float, default=defaults.classifier_learning_rate)
    parser.add_argument("--weight-decay", type=float, default=defaults.weight_decay)
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--num-workers", type=int, default=defaults.num_workers)
    return parser.parse_args()


def seed_everything(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def make_transforms(image_size):
    normalize = transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225))
    train = transforms.Compose([
        transforms.RandomResizedCrop(image_size, scale=(0.80, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.12, hue=0.03),
        transforms.ToTensor(),
        normalize,
    ])
    evaluation = make_evaluation_transform(image_size, mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225))
    return train, evaluation


def run_epoch(model, loader, criterion, device, optimizer=None):
    training = optimizer is not None
    model.train(training)
    if training:
        # Frozen BatchNorm statistics are retained during the classifier warm-up.
        for module in model.features.modules():
            if isinstance(module, nn.BatchNorm2d) and not any(p.requires_grad for p in module.parameters()):
                module.eval()

    total_loss = 0.0
    labels_all = []
    predictions_all = []
    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        if training:
            optimizer.zero_grad(set_to_none=True)
        with torch.set_grad_enabled(training):
            logits = model(images)
            loss = criterion(logits, labels)
            if training:
                loss.backward()
                optimizer.step()
        total_loss += loss.item() * labels.size(0)
        labels_all.extend(labels.detach().cpu().tolist())
        predictions_all.extend(logits.argmax(dim=1).detach().cpu().tolist())

    count = len(loader.dataset)
    return {"loss": total_loss / count, "accuracy": sum(a == b for a, b in zip(labels_all, predictions_all)) / count}, labels_all, predictions_all


def save_json(path: Path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def main():
    args = parse_args()
    config = TrainingConfig(
        image_size=args.image_size,
        batch_size=args.batch_size,
        epochs=args.epochs,
        freeze_epochs=args.freeze_epochs,
        learning_rate=args.learning_rate,
        classifier_learning_rate=args.classifier_learning_rate,
        weight_decay=args.weight_decay,
        seed=args.seed,
        num_workers=args.num_workers,
    )
    config.validate()
    seed_everything(config.seed)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    dataset, summary = inspect_dataset(args.data_dir, args.output_dir)
    if summary["corrupt_image_count"]:
        raise ValueError(f"Found {summary['corrupt_image_count']} unreadable images; see dataset_summary.json and repair the dataset before training")
    if len(dataset.classes) < 2:
        raise ValueError("Dataset must contain at least two class folders")

    group_mapping = load_group_mapping(args.groups_csv, args.data_dir)
    manifest_path = args.output_dir / "data_splits.json"
    manifest = build_split_manifest(dataset, config, group_mapping)
    save_json(manifest_path, manifest)
    indices = indices_from_manifest(dataset, manifest)
    save_json(args.output_dir / "class_mapping.json", {"class_to_idx": dataset.class_to_idx, "idx_to_class": dataset.classes})

    train_transform, eval_transform = make_transforms(config.image_size)
    train_dataset = ImageFolder(str(args.data_dir), transform=train_transform)
    eval_dataset = ImageFolder(str(args.data_dir), transform=eval_transform)
    if train_dataset.classes != dataset.classes:
        raise RuntimeError("Dataset class folders changed while preparing training")
    pin_memory = torch.cuda.is_available()
    train_loader = DataLoader(Subset(train_dataset, indices["train"]), batch_size=config.batch_size, shuffle=True,
                              num_workers=config.num_workers, pin_memory=pin_memory)
    val_loader = DataLoader(Subset(eval_dataset, indices["validation"]), batch_size=config.batch_size, shuffle=False,
                            num_workers=config.num_workers, pin_memory=pin_memory)
    test_loader = DataLoader(Subset(eval_dataset, indices["test"]), batch_size=config.batch_size, shuffle=False,
                             num_workers=config.num_workers, pin_memory=pin_memory)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}; classes: {len(dataset.classes)}; images: {len(dataset.samples)}")
    print(f"Split sizes — train: {len(train_loader.dataset)}, validation: {len(val_loader.dataset)}, test: {len(test_loader.dataset)}")
    print("Loading official torchvision MobileNetV2 ImageNet weights (first run may require a download).")
    model = create_model(len(dataset.classes), pretrained=True).to(device)

    for parameter in model.features.parameters():
        parameter.requires_grad = False
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.classifier.parameters(), lr=config.classifier_learning_rate, weight_decay=config.weight_decay)
    best_val_accuracy = -1.0
    history = []
    best_path = args.output_dir / "best_model.pth"

    for epoch in range(config.epochs):
        if epoch == config.freeze_epochs:
            for parameter in model.features.parameters():
                parameter.requires_grad = True
            optimizer = torch.optim.AdamW([
                {"params": model.features.parameters(), "lr": config.learning_rate},
                {"params": model.classifier.parameters(), "lr": config.classifier_learning_rate},
            ], weight_decay=config.weight_decay)

        started = time.time()
        train_stats, _, _ = run_epoch(model, train_loader, criterion, device, optimizer)
        val_stats, _, _ = run_epoch(model, val_loader, criterion, device)
        row = {"epoch": epoch + 1, "train_loss": train_stats["loss"], "train_accuracy": train_stats["accuracy"],
               "validation_loss": val_stats["loss"], "validation_accuracy": val_stats["accuracy"],
               "seconds": round(time.time() - started, 2)}
        history.append(row)
        save_json(args.output_dir / "training_metrics.json", history)
        print(f"Epoch {epoch + 1}/{config.epochs} — train loss {row['train_loss']:.4f}, acc {row['train_accuracy']:.4f}; "
              f"val loss {row['validation_loss']:.4f}, acc {row['validation_accuracy']:.4f} ({row['seconds']}s)")
        if val_stats["accuracy"] > best_val_accuracy:
            best_val_accuracy = val_stats["accuracy"]
            torch.save({key: value.detach().cpu() for key, value in model.state_dict().items()}, best_path)

    model_config = {
        "architecture": "mobilenet_v2",
        "model_version": f"mobilenet_v2-plantvillage-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "input_size": config.image_size,
        "normalization": {"mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225]},
        "num_classes": len(dataset.classes),
        "class_mapping_file": "class_mapping.json",
        "pretrained_initialization": config.pretrained_weights,
        "best_validation_accuracy": best_val_accuracy,
        "training_config": asdict(config),
        "dataset_dir": str(Path(args.data_dir).resolve()),
        "device": str(device),
        "split_grouping": "leaf_grouped" if group_mapping is not None else "stratified_image_level",
    }
    save_json(args.output_dir / "model_config.json", model_config)

    best_state = torch.load(best_path, map_location=device, weights_only=True)
    model.load_state_dict(best_state)
    test_stats, test_labels, test_predictions = run_epoch(model, test_loader, criterion, device)
    evaluation = calculate_metrics(test_labels, test_predictions, dataset.classes)
    evaluation["test_loss"] = test_stats["loss"]
    evaluation["test_accuracy"] = test_stats["accuracy"]
    write_evaluation(evaluation, dataset.classes, args.output_dir)
    print(f"Test accuracy: {test_stats['accuracy']:.4f}; macro F1: {evaluation['f1_macro']:.4f}")
    print(f"Model artifacts saved to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
