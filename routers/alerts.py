from fastapi import APIRouter, HTTPException
from postgrest.exceptions import APIError
from db.supabase_client import supabase

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("/{farm_id}")
async def get_alerts(farm_id: str):
    alerts: list[dict] = []

    # Fetch latest NDVI data
    try:
        ndvi_result = (
            supabase.table("ndvi_data")
            .select("mean_ndvi, stressed_area_pct")
            .eq("farm_id", farm_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
    except APIError as e:
        raise HTTPException(status_code=400, detail=f"Invalid farm ID: {e.message}")

    if ndvi_result.data:
        ndvi = ndvi_result.data[0]

        if ndvi["stressed_area_pct"] > 20:
            alerts.append({
                "type": "vegetation_stress",
                "message": (
                    f"{ndvi['stressed_area_pct']:.1f}% of the farm shows stressed vegetation "
                    f"(NDVI < 0.3). Consider irrigation or soil health check."
                ),
                "severity": "medium",
            })

        if ndvi["mean_ndvi"] < 0.3:
            alerts.append({
                "type": "critical_vegetation",
                "message": (
                    f"Mean NDVI is critically low at {ndvi['mean_ndvi']:.2f}. "
                    "Immediate field inspection recommended."
                ),
                "severity": "high",
            })

    # Fetch latest weather data
    try:
        weather_result = (
            supabase.table("weather_data")
            .select("temperature")
            .eq("farm_id", farm_id)
            .order("recorded_at", desc=True)
            .limit(1)
            .execute()
        )
    except APIError as e:
        raise HTTPException(status_code=400, detail=f"Invalid farm ID: {e.message}")

    if weather_result.data:
        temp = weather_result.data[0]["temperature"]
        if temp > 38:
            alerts.append({
                "type": "heat_stress",
                "message": (
                    f"Current temperature is {temp}°C. "
                    "Crops may experience heat stress. Ensure adequate irrigation."
                ),
                "severity": "high",
            })

    # If no alerts, return a positive all-clear
    if not alerts:
        alerts.append({
            "type": "all_clear",
            "message": "All monitored parameters are within normal ranges.",
            "severity": "low",
        })

    return alerts
