import os
import io
import logging

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

# ── Class labels ──
CLASS_NAMES = [
    "Healthy Leaves",
    "Dried Leaves",
    "Yellow Leaf",
    "Smut",
    "Viral Disease",
    "Brown Spot",
    "Sett Rot",
    "Brown Rust",
    "Pokkah Boeng",
    "Grassy Shoot",
    "Banded Chlorosis",
]

# ── Load model at module level ──
MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "ml_models", "disease_model.h5")

disease_model = None
try:
    from tensorflow import keras

    disease_model = keras.models.load_model(MODEL_PATH)
    logger.info("Disease detection model loaded successfully from %s", MODEL_PATH)
except Exception as exc:
    logger.error("Failed to load disease model from %s: %s", MODEL_PATH, exc)


def predict_disease(image_bytes: bytes) -> dict:
    """
    Predict sugarcane leaf disease from an image.

    Parameters
    ----------
    image_bytes : bytes
        Raw image file content.

    Returns
    -------
    dict with keys: predicted_class (str), confidence (float)
    """
    if disease_model is None:
        raise RuntimeError("Disease detection model is not loaded. Check ml_models/disease_model.h5.")

    # Preprocess
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = img.resize((224, 224))
    arr = np.array(img, dtype=np.float32) / 255.0
    arr = np.expand_dims(arr, axis=0)  # (1, 224, 224, 3)

    # Predict
    predictions = disease_model.predict(arr)
    class_idx = int(np.argmax(predictions[0]))
    confidence = float(predictions[0][class_idx])

    return {
        "predicted_class": CLASS_NAMES[class_idx],
        "confidence": round(confidence, 4),
    }
