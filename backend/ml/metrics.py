import csv
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score


def calculate_metrics(labels, predictions, class_names):
    label_ids = list(range(len(class_names)))
    report = classification_report(
        labels,
        predictions,
        labels=label_ids,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "precision_macro": float(precision_score(labels, predictions, labels=label_ids, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(labels, predictions, labels=label_ids, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(labels, predictions, labels=label_ids, average="macro", zero_division=0)),
        "classification_report": report,
        "confusion_matrix": confusion_matrix(labels, predictions, labels=label_ids).tolist(),
    }


def write_evaluation(metrics, class_names, output_dir: Path):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    serializable = {key: value for key, value in metrics.items() if key != "confusion_matrix"}
    (output_dir / "evaluation_results.json").write_text(json.dumps(serializable, indent=2), encoding="utf-8")
    with (output_dir / "confusion_matrix.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["actual / predicted", *class_names])
        writer.writerows([[name, *row] for name, row in zip(class_names, metrics["confusion_matrix"])])
    (output_dir / "classification_report.json").write_text(
        json.dumps(metrics["classification_report"], indent=2), encoding="utf-8"
    )
