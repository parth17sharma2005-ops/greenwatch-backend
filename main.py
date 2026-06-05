import os
import logging

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Load environment variables before anything else
load_dotenv()

from routers import farms, ndvi, weather, yield_prediction, disease, dashboard, alerts
from scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)

app = FastAPI(
    title="GreenWatch API",
    description="Precision agriculture backend — weather, NDVI, yield & disease prediction.",
    version="1.0.0",
)

# ── CORS ──
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
ALLOWED_ORIGINS = list({
    FRONTEND_URL,
    "http://localhost:3000",
    "http://localhost:5173",
    "http://0.0.0.0:3000",
    "http://0.0.0.0:5173",
})

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──
app.include_router(farms.router, prefix="/api")
app.include_router(ndvi.router, prefix="/api")
app.include_router(weather.router, prefix="/api")
app.include_router(yield_prediction.router, prefix="/api")
app.include_router(disease.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")


# ── Startup ──
@app.on_event("startup")
async def on_startup():
    start_scheduler()


# ── Health check ──
@app.get("/")
async def health_check():
    return {"status": "ok", "service": "GreenWatch API"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
