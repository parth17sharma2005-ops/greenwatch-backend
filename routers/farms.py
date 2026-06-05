import os

from fastapi import APIRouter, HTTPException
from models.schemas import FarmCreate, FarmResponse
from db.supabase_client import supabase

router = APIRouter(prefix="/farms", tags=["Farms"])

DEFAULT_FARMER_ID = os.getenv("DEFAULT_FARMER_ID", "a1b2c3d4-0000-0000-0000-000000000001")


@router.post("", response_model=FarmResponse)
async def create_farm(farm: FarmCreate):
    payload = farm.model_dump()
    payload["farmer_id"] = DEFAULT_FARMER_ID
    result = (
        supabase.table("farms")
        .insert(payload)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create farm.")
    row = result.data[0]
    return FarmResponse(
        farm_id=row["farm_id"],
        name=row["name"],
        area_ha=row["area_ha"],
        soil_type=row["soil_type"],
        crop_type=row["crop_type"],
        centroid_lat=row["centroid_lat"],
        centroid_lng=row["centroid_lng"],
        created_at=row["created_at"],
        boundary=row.get("boundary"),
    )


@router.get("", response_model=list[FarmResponse])
async def list_farms():
    result = supabase.table("farms").select("*").execute()
    return [
        FarmResponse(
            farm_id=r["farm_id"],
            name=r["name"],
            area_ha=r["area_ha"],
            soil_type=r["soil_type"],
            crop_type=r["crop_type"],
            centroid_lat=r["centroid_lat"],
            centroid_lng=r["centroid_lng"],
            created_at=r["created_at"],
            boundary=r.get("boundary"),
        )
        for r in result.data
    ]


@router.get("/{farm_id}", response_model=FarmResponse)
async def get_farm(farm_id: str):
    result = (
        supabase.table("farms")
        .select("*")
        .eq("farm_id", farm_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Farm not found.")
    r = result.data[0]
    return FarmResponse(
        farm_id=r["farm_id"],
        name=r["name"],
        area_ha=r["area_ha"],
        soil_type=r["soil_type"],
        crop_type=r["crop_type"],
        centroid_lat=r["centroid_lat"],
        centroid_lng=r["centroid_lng"],
        created_at=r["created_at"],
        boundary=r.get("boundary"),
    )


@router.put("/{farm_id}/boundary")
async def update_boundary(farm_id: str, boundary: str):
    result = (
        supabase.table("farms")
        .update({"boundary": boundary})
        .eq("farm_id", farm_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return {"message": "Boundary updated successfully."}
