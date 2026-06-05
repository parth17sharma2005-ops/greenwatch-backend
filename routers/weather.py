from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from postgrest.exceptions import APIError
from models.schemas import WeatherResponse
from db.supabase_client import supabase
from services.weather_service import fetch_weather

router = APIRouter(prefix="/weather", tags=["Weather"])


@router.get("/{farm_id}", response_model=WeatherResponse)
async def get_weather(farm_id: str):
    # Fetch farm centroid
    try:
        farm_result = (
            supabase.table("farms")
            .select("centroid_lat, centroid_lng")
            .eq("farm_id", farm_id)
            .execute()
        )
    except APIError as e:
        raise HTTPException(status_code=400, detail=f"Invalid farm ID: {e.message}")
    if not farm_result.data:
        raise HTTPException(status_code=404, detail="Farm not found.")

    farm = farm_result.data[0]
    lat = farm["centroid_lat"]
    lng = farm["centroid_lng"]

    try:
        weather = fetch_weather(lat, lng)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Weather API error: {exc}")

    recorded_at = datetime.now(timezone.utc).isoformat()

    # Store in weather_data table
    row = {
        "farm_id": farm_id,
        "temperature": weather["temperature"],
        "humidity": weather["humidity"],
        "rainfall": weather["rainfall"],
        "wind_speed": weather["wind_speed"],
        "cloud_coverage": weather["cloud_coverage"],
        "pressure": weather["pressure"],
        "recorded_at": recorded_at,
    }
    supabase.table("weather_data").insert(row).execute()

    return WeatherResponse(farm_id=farm_id, recorded_at=recorded_at, **weather)
