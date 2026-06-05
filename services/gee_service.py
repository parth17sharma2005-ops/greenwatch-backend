import os
import json
from datetime import datetime, timedelta

import ee
from dotenv import load_dotenv

load_dotenv()

GEE_SERVICE_ACCOUNT_EMAIL = os.getenv("GEE_SERVICE_ACCOUNT_EMAIL", "")
GEE_SERVICE_ACCOUNT_KEY_PATH = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./gee-key.json")
GEE_PROJECT_ID = os.getenv("GEE_PROJECT_ID", "")

# ── Authenticate & initialize ──
credentials = ee.ServiceAccountCredentials(
    GEE_SERVICE_ACCOUNT_EMAIL,
    GEE_SERVICE_ACCOUNT_KEY_PATH,
)
ee.Initialize(credentials, project=GEE_PROJECT_ID)


def _fetch_best_image(geometry: ee.Geometry, days_back: int) -> ee.Image | None:
    """Return the least-cloudy Sentinel-2 image within `days_back` days."""
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days_back)

    collection = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(geometry)
        .filterDate(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .sort("CLOUDY_PIXEL_PERCENTAGE")
    )

    count = collection.size().getInfo()
    if count == 0:
        return None
    return ee.Image(collection.first())


def compute_ndvi(boundary_geojson: str, farm_id: str) -> dict:
    """
    Compute NDVI statistics for a farm boundary.

    Parameters
    ----------
    boundary_geojson : str
        GeoJSON string representing the farm boundary polygon.
    farm_id : str
        Identifier for the farm (used in error messages).

    Returns
    -------
    dict with keys: mean_ndvi, min_ndvi, max_ndvi, std_ndvi,
                    stressed_area_pct, image_date, pixels
    """
    geojson = json.loads(boundary_geojson)
    geometry = ee.Geometry(geojson)

    # Try 30 days first, then fall back to 60
    image = _fetch_best_image(geometry, days_back=30)
    if image is None:
        image = _fetch_best_image(geometry, days_back=60)
    if image is None:
        raise RuntimeError(
            f"No suitable Sentinel-2 image found for farm {farm_id} in the last 60 days."
        )

    # Compute NDVI and clip to boundary
    ndvi = image.normalizedDifference(["B8", "B4"]).rename("ndvi").clip(geometry)

    # Extract image date
    image_date = (
        datetime.utcfromtimestamp(image.date().getInfo()["value"] / 1000)
        .strftime("%Y-%m-%d")
    )

    # Sample ~200 pixels within the boundary
    samples = ndvi.sample(region=geometry, numPixels=200, geometries=True).getInfo()

    pixels: list[dict] = []
    ndvi_values: list[float] = []

    for feat in samples.get("features", []):
        coords = feat["geometry"]["coordinates"]
        val = feat["properties"].get("ndvi")
        if val is not None:
            pixels.append({"lat": coords[1], "lng": coords[0], "ndvi_value": round(val, 4)})
            ndvi_values.append(val)

    if not ndvi_values:
        raise RuntimeError(f"NDVI sampling returned 0 valid pixels for farm {farm_id}.")

    import numpy as np

    arr = np.array(ndvi_values)
    stressed_count = int(np.sum(arr < 0.3))

    # Get GEE tile URLs for satellite and NDVI visualisation
    satellite_tile_url = None
    ndvi_tile_url = None
    try:
        rgb_map = image.getMapId({"min": 0, "max": 3000, "bands": ["B4", "B3", "B2"]})
        satellite_tile_url = rgb_map["tile_fetcher"].url_format
    except Exception as exc:
        logger.warning("Could not get satellite tile URL: %s", exc)
    try:
        ndvi_palette = ["#dc2626", "#f97316", "#a3e635", "#16a34a"]
        ndvi_map = ndvi.getMapId({"min": 0, "max": 1, "palette": ndvi_palette})
        ndvi_tile_url = ndvi_map["tile_fetcher"].url_format
    except Exception as exc:
        logger.warning("Could not get NDVI tile URL: %s", exc)

    return {
        "mean_ndvi": round(float(np.mean(arr)), 4),
        "min_ndvi": round(float(np.min(arr)), 4),
        "max_ndvi": round(float(np.max(arr)), 4),
        "std_ndvi": round(float(np.std(arr)), 4),
        "stressed_area_pct": round(stressed_count / len(ndvi_values) * 100, 2),
        "image_date": image_date,
        "pixels": pixels,
        "satellite_tile_url": satellite_tile_url,
        "ndvi_tile_url": ndvi_tile_url,
    }
