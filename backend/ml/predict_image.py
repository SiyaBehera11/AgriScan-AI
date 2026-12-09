import argparse
import json
from pathlib import Path

import torch
from PIL import Image, UnidentifiedImageError

from .model import create_model
from .preprocessing import make_evaluation_transform


def main():
    parser = argparse.ArgumentParser(description="Run a local top-three check with a trained AgriScan checkpoint")
    parser.add_argument("image", type=Path, help="Path to a JPG or PNG leaf image")
    parser.add_argument("--model-dir", type=Path, required=True)
    args = parser.parse_args()

    config = json.loads((args.model_dir / "model_config.json").read_text(encoding="utf-8"))
    mapping = json.loads((args.model_dir / "class_mapping.json").read_text(encoding="utf-8"))["idx_to_class"]
    try:
        with Image.open(args.image) as image:
            image = image.convert("RGB")
    except (OSError, UnidentifiedImageError) as error:
        raise SystemExit("Could not read the image; choose a valid JPG or PNG file.") from error

    size = config["input_size"]
    preprocess = make_evaluation_transform(size, config["normalization"]["mean"], config["normalization"]["std"])
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = create_model(config["num_classes"], pretrained=False).to(device)
    weights = torch.load(args.model_dir / "best_model.pth", map_location=device, weights_only=True)
    model.load_state_dict(weights)
    model.eval()
    with torch.inference_mode():
        probabilities = torch.softmax(model(preprocess(image).unsqueeze(0).to(device)), dim=1)[0]
    values, indices = torch.topk(probabilities, k=min(3, len(mapping)))
    result = {
        "model_version": config["model_version"],
        "note": "Model confidence is not clinical certainty; PlantVillage results may not generalize to field photographs.",
        "top_predictions": [
            {"class_name": mapping[index], "probability": round(float(value), 6)}
            for value, index in zip(values.cpu().tolist(), indices.cpu().tolist())
        ],
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
