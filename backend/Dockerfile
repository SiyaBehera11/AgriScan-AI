FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AGRISCAN_MODEL_DIR=/app/backend/models/plantvillage_mobilenet_v2

WORKDIR /app/backend
COPY backend/requirements.txt backend/requirements-ml.txt ./
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements.txt -r requirements-ml.txt

COPY backend/app ./app
COPY backend/ml ./ml
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
