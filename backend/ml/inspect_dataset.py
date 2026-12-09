import argparse
from pathlib import Path

from .config import DEFAULT_DATA_DIR, DEFAULT_OUTPUT_DIR
from .dataset import inspect_dataset


def main():
    parser = argparse.ArgumentParser(description="Inspect PlantVillage class folders and validate image readability")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    _, summary = inspect_dataset(args.data_dir, args.output_dir)
    print(f"Images: {summary['num_images']}; classes: {summary['num_classes']}; unreadable: {summary['corrupt_image_count']}")
    for name, count in summary["class_counts"].items():
        print(f"{name}: {count}")
    if summary["corrupt_images"]:
        print(f"Unreadable file list: {args.output_dir / 'dataset_summary.json'}")


if __name__ == "__main__":
    main()
