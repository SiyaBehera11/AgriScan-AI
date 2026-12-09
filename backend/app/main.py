from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes.analytics import router as analytics_router
from .api.routes.diseases import router as diseases_router
from .api.routes.exports import router as exports_router
from .api.routes.health import router as health_router
from .api.routes.history import router as history_router
from .api.routes.prediction import router as prediction_router
from . import models  # noqa: F401 - registers ORM tables
from .database import SessionLocal, initialize_database
from .disease_catalog import seed_disease_library
from .services.model_predictor import predictor


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    with SessionLocal() as db:
        seed_disease_library(db)
    predictor.load_if_available()
    yield


app = FastAPI(title="AgriScan AI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
app.include_router(health_router)
app.include_router(prediction_router)
app.include_router(history_router)
app.include_router(diseases_router)
app.include_router(analytics_router)
app.include_router(exports_router)
