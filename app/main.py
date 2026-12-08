"""Pyrenex Risk API — entry point.

TODO — Complete the routes /info and /predict.
"""
from __future__ import annotations

import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from loguru import logger

from app.middleware import LoggingMiddleware
from app.schemas import HealthResponse, LoanApplication, Prediction

# --- Loguru configuration ---------------------------------------------------

LOGS_DIR = Path(__file__).parent.parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

LOG_LEVEL = (os.getenv("LOG_LEVEL") or "INFO").upper()

logger.remove()
logger.add(sys.stderr, level=LOG_LEVEL, colorize=True)
logger.add(
    LOGS_DIR / "api.log",
    rotation="10 MB",
    retention="7 days",
    compression="gz",
    serialize=True,
    enqueue=True,
    level="INFO",
)


# --- Lifespan ---------------------------------------------------------------

MODELS_DIR = Path(__file__).parent.parent / "models"
MODEL_PATH = MODELS_DIR / "pyrenex_risk_v2.joblib"
META_PATH = MODELS_DIR / "pyrenex_risk_v2.json"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load model + metadata at startup, release at shutdown."""
    if not MODEL_PATH.exists():
        raise RuntimeError(f"Model file not found at {MODEL_PATH}")
    if not META_PATH.exists():
        raise RuntimeError(f"Metadata file not found at {META_PATH}")

    app.state.model = joblib.load(MODEL_PATH)
    app.state.metadata = json.loads(META_PATH.read_text(encoding="utf-8"))
    logger.info(
        "Model loaded: {name} {version}",
        name=app.state.metadata["model_name"],
        version=app.state.metadata["model_version"],
    )
    yield
    app.state.model = None
    logger.info("Model released")


app = FastAPI(
    title="Pyrenex Risk API",
    version="0.1.0",
    description="API serving the Pyrenex Crédit credit-risk scoring model.",
    lifespan=lifespan,
)
app.add_middleware(LoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

bearer_scheme = HTTPBearer(auto_error=False)


# --- Routes -----------------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness check."""
    if not hasattr(app.state, "model") or app.state.model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    return HealthResponse(status="ok")


@app.get("/info")
async def info() -> dict:
    """Return loaded model metadata.
    """
    return {
        "model_version": app.state.metadata["model_version"],
        "created_at": app.state.metadata["created_at"],
        "sklearn_version": app.state.metadata["sklearn_version"],
        "dataset_sha256": app.state.metadata["dataset_sha256"],
        "metrics_holdout": app.state.metadata["metrics_holdout"],
        "api_version": app.version,
    }


@app.post(
    "/predict",
    response_model=Prediction,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
async def predict(application: LoanApplication, request: Request) -> Prediction:
    """Predict default risk for one loan application."""
    request_id = getattr(request.state, "request_id", "")
    model = getattr(app.state, "model", None)
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Model not loaded",
        )

    try:
        df = pd.DataFrame([application.model_dump()])
        prediction = int(model.predict(df)[0])
        probability = float(model.predict_proba(df)[0][1])
    except Exception as exc:
        logger.bind(request_id=request_id).exception("Model prediction failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Model prediction error",
        ) from exc

    model_version = app.state.metadata["model_version"]
    logger.bind(request_id=request_id, model_version=model_version).info(
        "Prediction served ({model_version})",
        model_version=model_version,
    )

    return Prediction(
        prediction=prediction,
        probability=probability,
        model_version=model_version,
        request_id=request_id,
    )
