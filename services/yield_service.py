import os
import logging

import numpy as np
import joblib

logger = logging.getLogger(__name__)

# ── Label encoding maps ──
SOIL_TYPE_MAP = {
    "Black": 0,
    "Red": 1,
    "Alluvial": 2,
    "Laterite": 3,
    "Sandy": 4,
}

CROP_TYPE_MAP = {
    "Sugarcane": 0,
}

# ── Load model at module level ──
MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "ml_models", "yield_model.pkl")

try:
    yield_model = joblib.load(MODEL_PATH)
    logger.info("Yield prediction model loaded successfully from %s", MODEL_PATH)
except Exception as exc:
    yield_model = None
    logger.error("Failed to load yield model from %s: %s", MODEL_PATH, exc)


def predict_yield(
    temperature: float,
    rainfall: float,
    humidity: float,
    soil_type: str,
    crop_type: str,
    growth_period_days: int,
) -> float:
    """
    Predict crop yield using the trained Random Forest model.

    Parameters
    ----------
    temperature, rainfall, humidity : float
        Weather / environmental features.
    soil_type : str
        One of: Black, Red, Alluvial, Laterite, Sandy.
    crop_type : str
        Currently only "Sugarcane" is supported.
    growth_period_days : int
        Number of days since planting.

    Returns
    -------
    float – Predicted yield value.
    """
    if yield_model is None:
        raise RuntimeError("Yield prediction model is not loaded. Check ml_models/yield_model.pkl.")

    soil_encoded = SOIL_TYPE_MAP.get(soil_type)
    if soil_encoded is None:
        raise ValueError(f"Unknown soil_type '{soil_type}'. Expected one of {list(SOIL_TYPE_MAP)}")

    crop_encoded = CROP_TYPE_MAP.get(crop_type)
    if crop_encoded is None:
        raise ValueError(f"Unknown crop_type '{crop_type}'. Expected one of {list(CROP_TYPE_MAP)}")

    features = np.array([[
        temperature,
        rainfall,
        humidity,
        soil_encoded,
        crop_encoded,
        growth_period_days,
    ]])

    prediction = yield_model.predict(features)
    return float(prediction[0])
