from fastapi import APIRouter, HTTPException
from postgrest.exceptions import APIError
from db.supabase_client import supabase

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/{farm_id}")
async def get_dashboard(farm_id: str):
    # Verify farm exists
    try:
        farm_result = (
            supabase.table("farms")
            .select("*")
            .eq("farm_id", farm_id)
            .execute()
        )
    except APIError as e:
        raise HTTPException(status_code=400, detail=f"Invalid farm ID: {e.message}")
    if not farm_result.data:
        raise HTTPException(status_code=404, detail="Farm not found.")

    # Latest weather
    weather_result = (
        supabase.table("weather_data")
        .select("*")
        .eq("farm_id", farm_id)
        .order("recorded_at", desc=True)
        .limit(1)
        .execute()
    )
    latest_weather = weather_result.data[0] if weather_result.data else None

    # Latest NDVI
    ndvi_result = (
        supabase.table("ndvi_data")
        .select("*")
        .eq("farm_id", farm_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    latest_ndvi = ndvi_result.data[0] if ndvi_result.data else None

    # Last 5 disease predictions
    disease_result = (
        supabase.table("disease_predictions")
        .select("*")
        .eq("farm_id", farm_id)
        .order("created_at", desc=True)
        .limit(5)
        .execute()
    )

    # Last 5 yield predictions
    yield_result = (
        supabase.table("yield_predictions")
        .select("*")
        .eq("farm_id", farm_id)
        .order("created_at", desc=True)
        .limit(5)
        .execute()
    )

    # Last 30 weather records (for historical charts)
    weather_history_result = (
        supabase.table("weather_data")
        .select("*")
        .eq("farm_id", farm_id)
        .order("recorded_at", desc=True)
        .limit(30)
        .execute()
    )

    return {
        "farm": farm_result.data[0],
        "latest_weather": latest_weather,
        "latest_ndvi": latest_ndvi,
        "recent_disease_predictions": disease_result.data,
        "recent_yield_predictions": yield_result.data,
        "weather_history": weather_history_result.data,
    }
