from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from models.schemas import DiseaseResponse
from db.supabase_client import supabase
from services.disease_service import predict_disease

router = APIRouter(prefix="/predict", tags=["Disease Detection"])


@router.post("/disease", response_model=DiseaseResponse)
async def predict_disease_route(
    file: UploadFile = File(...),
    farm_id: str = Form(...),
):
    image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        result = predict_disease(image_bytes)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    # Store prediction
    row = {
        "farm_id": farm_id,
        "predicted_class": result["predicted_class"],
        "confidence": result["confidence"],
        "image_url": "",  # placeholder — no storage upload for now
    }
    supabase.table("disease_predictions").insert(row).execute()

    return DiseaseResponse(
        predicted_class=result["predicted_class"],
        confidence=result["confidence"],
    )
