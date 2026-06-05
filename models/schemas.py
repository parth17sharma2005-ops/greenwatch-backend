from pydantic import BaseModel


# ── Farm ──

class FarmCreate(BaseModel):
    name: str
    area_ha: float
    soil_type: str
    crop_type: str
    boundary: str  # GeoJSON string
    centroid_lat: float
    centroid_lng: float


class FarmResponse(BaseModel):
    farm_id: str
    name: str
    area_ha: float
    soil_type: str
    crop_type: str
    centroid_lat: float
    centroid_lng: float
    created_at: str
    boundary: str | None = None


# ── Yield ──

class YieldRequest(BaseModel):
    farm_id: str
    temperature: float
    rainfall: float
    humidity: float
    soil_type: str
    crop_type: str
    growth_period_days: int


class YieldResponse(BaseModel):
    farm_id: str
    predicted_yield: float


# ── Weather ──

class WeatherResponse(BaseModel):
    farm_id: str
    temperature: float
    humidity: float
    rainfall: float
    wind_speed: float
    cloud_coverage: float
    pressure: float
    recorded_at: str


# ── NDVI ──

class NDVIPixel(BaseModel):
    lat: float
    lng: float
    ndvi_value: float


class NDVIResponse(BaseModel):
    farm_id: str
    mean_ndvi: float
    min_ndvi: float
    max_ndvi: float
    std_ndvi: float
    stressed_area_pct: float
    image_date: str
    satellite_tile_url: str | None = None
    ndvi_tile_url: str | None = None


# ── Disease ──

class DiseaseResponse(BaseModel):
    predicted_class: str
    confidence: float
