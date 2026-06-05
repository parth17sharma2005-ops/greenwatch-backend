from fastapi import APIRouter, HTTPException
from models.schemas import YieldRequest, YieldResponse
from db.supabase_client import supabase
from services.yield_service import predict_yield

router = APIRouter(prefix="/predict", tags=["Yield Prediction"])


@router.post("/yield", response_model=YieldResponse)
async def predict_yield_route(payload: YieldRequest):
    try:
        result = predict_yield(
            temperature=payload.temperature,
            rainfall=payload.rainfall,
            humidity=payload.humidity,
            soil_type=payload.soil_type,
            crop_type=payload.crop_type,
            growth_period_days=payload.growth_period_days,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Store prediction
    row = {
        "farm_id": payload.farm_id,
        "predicted_yield": result,
        "temperature": payload.temperature,
        "rainfall": payload.rainfall,
        "humidity": payload.humidity,
        "soil_type": payload.soil_type,
        "crop_type": payload.crop_type,
        "growth_period_days": payload.growth_period_days,
    }
    supabase.table("yield_predictions").insert(row).execute()

    return YieldResponse(farm_id=payload.farm_id, predicted_yield=result)
