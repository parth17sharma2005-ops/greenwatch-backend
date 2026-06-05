from fastapi import APIRouter, HTTPException
from postgrest.exceptions import APIError
from models.schemas import NDVIResponse, NDVIPixel
from db.supabase_client import supabase
from services.gee_service import compute_ndvi

router = APIRouter(prefix="/ndvi", tags=["NDVI"])


@router.get("/{farm_id}", response_model=NDVIResponse)
async def get_ndvi(farm_id: str):
    # Fetch farm boundary
    try:
        farm_result = (
            supabase.table("farms")
            .select("boundary")
            .eq("farm_id", farm_id)
            .execute()
        )
    except APIError as e:
        raise HTTPException(status_code=400, detail=f"Invalid farm ID: {e.message}")
    if not farm_result.data:
        raise HTTPException(status_code=404, detail="Farm not found.")

    boundary = farm_result.data[0]["boundary"]
    if not boundary:
        raise HTTPException(status_code=400, detail="Farm has no boundary defined.")

    try:
        ndvi_result = compute_ndvi(boundary, farm_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    # Store summary in ndvi_data table
    summary_row = {
        "farm_id": farm_id,
        "mean_ndvi": ndvi_result["mean_ndvi"],
        "min_ndvi": ndvi_result["min_ndvi"],
        "max_ndvi": ndvi_result["max_ndvi"],
        "std_ndvi": ndvi_result["std_ndvi"],
        "stressed_area_pct": ndvi_result["stressed_area_pct"],
        "image_date": ndvi_result["image_date"],
    }
    insert_result = supabase.table("ndvi_data").insert(summary_row).execute()

    if not insert_result.data:
        raise HTTPException(status_code=500, detail="Failed to store NDVI data.")

    ndvi_record_id = insert_result.data[0]["id"]

    # Store pixels in ndvi_pixels table
    pixel_rows = [
        {
            "ndvi_data_id": ndvi_record_id,
            "lat": px["lat"],
            "lng": px["lng"],
            "ndvi_value": px["ndvi_value"],
        }
        for px in ndvi_result["pixels"]
    ]
    if pixel_rows:
        supabase.table("ndvi_pixels").insert(pixel_rows).execute()

    return NDVIResponse(
        farm_id=farm_id,
        mean_ndvi=ndvi_result["mean_ndvi"],
        min_ndvi=ndvi_result["min_ndvi"],
        max_ndvi=ndvi_result["max_ndvi"],
        std_ndvi=ndvi_result["std_ndvi"],
        stressed_area_pct=ndvi_result["stressed_area_pct"],
        image_date=ndvi_result["image_date"],
        satellite_tile_url=ndvi_result.get("satellite_tile_url"),
        ndvi_tile_url=ndvi_result.get("ndvi_tile_url"),
    )


@router.get("/pixels/{farm_id}", response_model=list[NDVIPixel])
async def get_ndvi_pixels(farm_id: str):
    # Fetch the latest ndvi_data record for this farm
    try:
        ndvi_result = (
            supabase.table("ndvi_data")
            .select("id")
            .eq("farm_id", farm_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
    except APIError as e:
        raise HTTPException(status_code=400, detail=f"Invalid farm ID: {e.message}")
    if not ndvi_result.data:
        raise HTTPException(status_code=404, detail="No NDVI data found for this farm.")

    ndvi_data_id = ndvi_result.data[0]["id"]

    pixels_result = (
        supabase.table("ndvi_pixels")
        .select("lat, lng, ndvi_value")
        .eq("ndvi_data_id", ndvi_data_id)
        .execute()
    )

    return [
        NDVIPixel(lat=p["lat"], lng=p["lng"], ndvi_value=p["ndvi_value"])
        for p in pixels_result.data
    ]
