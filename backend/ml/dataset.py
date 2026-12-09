import csv
import json
from pathlib import Path

import cv2
from torchvision.datasets import ImageFolder

from .splits import make_splits


def inspect_dataset(data_dir: Path, report_dir: Path):
    data_dir = Path(data_dir).resolve()
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {data_dir}")

    dataset = ImageFolder(str(data_dir))
    if not dataset.classes:
        raise ValueError("No class folders were found in the dataset directory")

    corrupt = []
    for path, _ in dataset.samples:
        image = cv2.imread(path, cv2.IMREAD_COLOR)
        if image is None or image.size == 0:
            corrupt.append(Path(path).relative_to(data_dir).as_posix())

    counts = {class_name: 0 for class_name in dataset.classes}
    for _, class_index in dataset.samples:
        counts[dataset.classes[class_index]] += 1

    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    with (report_dir / "class_counts.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["class_name", "image_count"])
        writer.writerows(counts.items())

    summary = {
        "dataset_dir": str(data_dir),
        "num_classes": len(dataset.classes),
        "num_images": len(dataset.samples),
        "class_to_idx": dataset.class_to_idx,
        "class_counts": counts,
        "corrupt_image_count": len(corrupt),
        "corrupt_images": corrupt,
    }
    (report_dir / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return dataset, summary


def load_group_mapping(groups_csv: Path | None, data_dir: Path):
    if groups_csv is None:
        return None
    data_dir = Path(data_dir).resolve()
    mapping = {}
    with Path(groups_csv).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not {"relative_path", "group_id"}.issubset(reader.fieldnames):
            raise ValueError("groups CSV must have relative_path and group_id columns")
        for row in reader:
            relative_path = Path(row["relative_path"]).as_posix().lstrip("./")
            if not row["group_id"].strip():
                raise ValueError(f"Empty group_id for {relative_path}")
            if relative_path in mapping:
                raise ValueError(f"Duplicate path in groups CSV: {relative_path}")
            mapping[relative_path] = row["group_id"].strip()

    expected = {Path(path).relative_to(data_dir).as_posix() for path, _ in ImageFolder(str(data_dir)).samples}
    missing = expected.difference(mapping)
    extra = set(mapping).difference(expected)
    if missing or extra:
        raise ValueError(f"groups CSV must cover dataset paths exactly (missing={len(missing)}, extra={len(extra)})")
    return mapping


def build_split_manifest(dataset, split_config, group_mapping=None):
    data_dir = Path(dataset.root)
    samples = [(Path(path).relative_to(data_dir).as_posix(), class_index) for path, class_index in dataset.samples]
    splits = make_splits(
        samples,
        train_fraction=split_config.train_fraction,
        validation_fraction=split_config.validation_fraction,
        test_fraction=split_config.test_fraction,
        seed=split_config.seed,
        group_by_path=group_mapping,
    )
    return {
        "seed": split_config.seed,
        "fractions": {
            "train": split_config.train_fraction,
            "validation": split_config.validation_fraction,
            "test": split_config.test_fraction,
        },
        "splits": {name: [samples[index][0] for index in indices] for name, indices in splits.items()},
    }


def indices_from_manifest(dataset, manifest):
    data_dir = Path(dataset.root)
    path_to_index = {Path(path).relative_to(data_dir).as_posix(): index for index, (path, _) in enumerate(dataset.samples)}
    all_paths = set(path_to_index)
    listed = [path for paths in manifest["splits"].values() for path in paths]
    if len(listed) != len(set(listed)):
        raise ValueError("Split manifest contains overlapping image paths")
    if set(listed) != all_paths:
        raise ValueError("Dataset files differ from the saved split manifest; retrain or restore the exact dataset")
    return {name: [path_to_index[path] for path in paths] for name, paths in manifest["splits"].items()}
