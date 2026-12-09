# AgriScan AI

AgriScan AI is a local-first plant leaf disease screening application. It combines a React dashboard, a FastAPI service, SQLite diagnosis history, and a MobileNetV2 image-classification pipeline trained for the PlantVillage classes.

> **Research/demo use:** This project is not an agricultural diagnostic service. Predictions can be wrong, especially for field photos, crops outside the supported list, fruit photos, or images that differ from PlantVillage's controlled image conditions. Confirm important crop decisions with a local agricultural expert.

## Contents

- [Features](#features)
- [Supported plants](#supported-plants)
- [Requirements](#requirements)
- [Run the application](#run-the-application)
- [Configure the trained model](#configure-the-trained-model)
- [Train and evaluate a model](#train-and-evaluate-a-model)
- [API overview](#api-overview)
- [Project structure](#project-structure)
- [Data, model, and limitations](#data-model-and-limitations)
- [Docker Compose](#docker-compose)

## Features

- Upload and preview a leaf image for classification.
- View dashboard summaries, diagnosis history, analytics, and a disease information library.
- Filter and search history; export matching records to CSV.
- Download a PDF report for a saved diagnosis.
- Store diagnosis metadata in SQLite and uploaded images locally.
- Train and evaluate a MobileNetV2 classifier with reproducible train/validation/test splits.
- Return an **Inconclusive** result when the top prediction is below the configured confidence threshold.

## Supported plants

The PlantVillage dataset used for this model contains 38 plant/disease labels covering 14 plant types: apple, blueberry, cherry, corn (maize), grape, orange, peach, bell pepper, potato, raspberry, soybean, squash, strawberry, and tomato. Labels include healthy leaves and selected diseases; this is not a complete catalogue of crop diseases. Banana and other plants outside this list are unsupported.

## Requirements

- Windows, macOS, or Linux
- Python 3.11 recommended
- Node.js 20 or later and npm
- Git
- For model training: PyTorch and torchvision, plus enough disk space for the dataset and checkpoints. A compatible CUDA setup is optional; CPU training is much slower.

## Run the application

Open two terminals from the repository root.

### 1. Backend

```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-ml.txt
python -m uvicorn app.main:app --reload --port 8000
```

If PowerShell blocks environment activation, use the venv's Python directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-ml.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

The API documentation is at <http://127.0.0.1:8000/docs>; the health endpoint is <http://127.0.0.1:8000/api/health>.

### 2. Frontend

In a second terminal, from the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite (usually <http://localhost:5173>). Vite forwards `/api` requests to the backend on port 8000. SQLite is created under `backend/data/` when the API starts.

## Configure the trained model

The model weights and image dataset are **not committed to this repository**. A fresh clone can run the UI and API, but predictions remain unavailable until the model dependencies and artifacts are installed locally.

Place these files together in `backend/models/plantvillage_mobilenet_v2/`:

- `best_model.pth`
- `model_config.json`
- `class_mapping.json`

Set `AGRISCAN_MODEL_DIR` if the artifacts are stored in another directory. Restart the backend after placing or changing the files. Check `/api/health`; it should return `"model_available": true` and `"model_status": "ready"`.

The app defaults to a confidence threshold of `0.60`. Change it with `AGRISCAN_CONFIDENCE_THRESHOLD` (a number from 0 to 1). Confidence is a model probability for one image, not the measured accuracy of the model or certainty that a diagnosis is correct.

## Train and evaluate a model

### Get the dataset

Download the PlantVillage dataset from [Mendeley Data](https://data.mendeley.com/datasets/tywbtsjrjv/1) and extract its RGB `color` image tree to `backend/data/plantvillage/raw/color`. Keep the dataset out of Git; the repository's `.gitignore` excludes `backend/data/`.

### Install training dependencies

From `backend/`:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt -r requirements-ml.txt
```

### Inspect, train, and evaluate

Run these from `backend/` after activating the environment:

```powershell
python -m ml.inspect_dataset --data-dir data/plantvillage/raw/color --output-dir models/plantvillage_mobilenet_v2
python -m ml.train --data-dir data/plantvillage/raw/color --output-dir models/plantvillage_mobilenet_v2
python -m ml.evaluate --data-dir data/plantvillage/raw/color --model-dir models/plantvillage_mobilenet_v2
python -m ml.predict_image path\to\leaf.jpg --model-dir models/plantvillage_mobilenet_v2
```

Training uses MobileNetV2 initialized with torchvision ImageNet weights, then replaces the classifier and fine-tunes it for the discovered classes. The pipeline uses ImageNet normalization, training-only augmentation, and a deterministic class-stratified 70/15/15 train/validation/test split. GPU is used when available; CPU training can take a long time. Defaults and command-line options are in `backend/ml/config.py` and the training modules.

The pipeline saves model weights, mappings, split records, and evaluation reports in the output directory. These artifacts are ignored by Git. Keep a backup of the model files and provide them separately when deploying the app.

### Existing local benchmark

The model trained in the original development workspace used a balanced subset of 9,402 unaugmented PlantVillage images across 38 labels. Its held-out PlantVillage test split scored 93.63% top-1 accuracy and 93.63% macro-F1. These are dataset-split results, not independently verified real-world or field accuracy. Results can be substantially lower on photos with complex backgrounds, multiple leaves, unusual lighting, or crops not in the supported classes.

## API overview

- `GET /api/health` — service and model readiness.
- `POST /api/predict` — classify an uploaded image (`multipart/form-data`, field name `file`).
- `GET /api/history` and `GET /api/history/{id}` — browse saved diagnoses.
- `GET /api/history/{id}/image` — retrieve a stored diagnosis image.
- `GET /api/dashboard/stats` — dashboard totals and distributions.
- `GET /api/analytics` — trend and plant/disease summaries.
- `GET /api/diseases` and `GET /api/diseases/{id}` — disease information.
- `GET /api/export/csv` — export filtered history.
- `GET /api/report/{id}` — download a diagnosis PDF report.

Images are validated for format, file size, and dimensions before inference. Successful results are stored in the local SQLite database; uploaded images are kept under `backend/uploads/` with generated filenames. Results below the confidence threshold are marked inconclusive. Do not use the output as the sole basis for pesticide or crop-treatment decisions.

## Project structure

```text
backend/       FastAPI app, SQLite models, ML training and inference code
frontend/      React, TypeScript, and Vite application
deploy/        Nginx configuration for the containerized frontend
docker-compose.yml
```

Local datasets, model weights, uploaded images, SQLite databases, Python environments, and frontend build output are excluded by `.gitignore`.

## Data, model, and limitations

PlantVillage provides labeled images of healthy and diseased leaves. Its images were collected in controlled conditions; performance on field images can differ. The training code supports an optional `--groups-csv` file with `relative_path,group_id` columns to keep images from the same leaf together across splits when such metadata is available.

Dataset citation: J. Arun Pandian and G. Geetharamani, “Data for: Identification of Plant Leaf Diseases Using a 9-layer Deep Convolutional Neural Network” (2019), [Mendeley Data, DOI 10.17632/tywbtsjrjv.1](https://doi.org/10.17632/tywbtsjrjv.1). See the dataset page for its license and terms before redistributing images. Source dataset information and research context are available from the [PlantVillage dataset repository](https://github.com/spMohanty/PlantVillage-Dataset) and [Mohanty et al. (2016)](https://doi.org/10.3389/fpls.2016.01419).

This repository does not include the dataset or trained weights. Check the dataset and pretrained-weight licenses before redistribution or commercial use. Secure the API and persistent storage before exposing a deployment to the public internet; the default SQLite setup is intended for a small, single-instance application.

## Docker Compose

From the project root:

```powershell
docker compose up --build
```

Open <http://localhost:8080>. Docker Compose starts the FastAPI service and static Nginx frontend. Persistent volumes hold SQLite data and uploads. The model directory is mounted for inference, but a fresh checkout still needs valid model artifacts placed in `backend/models/plantvillage_mobilenet_v2/`. The container uses CPU inference; GPU passthrough is not configured. Set `AGRISCAN_PORT` to change the host port, and review the Compose environment for upload-size and confidence-threshold settings.

