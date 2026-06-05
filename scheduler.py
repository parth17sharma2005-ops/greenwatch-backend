import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from db.supabase_client import supabase
from services.weather_service import fetch_weather
from services.gee_service import compute_ndvi

logger = logging.getLogger(__name__)


async def _refresh_weather():
    """Fetch and store current weather for every farm."""
    logger.info("Scheduled job: refreshing weather data for all farms...")
    from datetime import datetime, timezone

    farms = supabase.table("farms").select("id, centroid_lat, centroid_lng").execute()

    for farm in farms.data:
        try:
            weather = fetch_weather(farm["centroid_lat"], farm["centroid_lng"])
            row = {
                "farm_id": farm["id"],
                **weather,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }
            supabase.table("weather_data").insert(row).execute()
            logger.info("Weather updated for farm %s", farm["id"])
        except Exception as exc:
            logger.error("Weather refresh failed for farm %s: %s", farm["id"], exc)


async def _refresh_ndvi():
    """Compute and store NDVI for every farm."""
    logger.info("Scheduled job: refreshing NDVI data for all farms...")

    farms = supabase.table("farms").select("id, boundary").execute()

    for farm in farms.data:
        if not farm.get("boundary"):
            logger.warning("Skipping farm %s — no boundary defined.", farm["id"])
            continue
        try:
            result = compute_ndvi(farm["boundary"], farm["id"])

            summary_row = {
                "farm_id": farm["id"],
                "mean_ndvi": result["mean_ndvi"],
                "min_ndvi": result["min_ndvi"],
                "max_ndvi": result["max_ndvi"],
                "std_ndvi": result["std_ndvi"],
                "stressed_area_pct": result["stressed_area_pct"],
                "image_date": result["image_date"],
            }
            insert_result = supabase.table("ndvi_data").insert(summary_row).execute()
            ndvi_record_id = insert_result.data[0]["id"]

            pixel_rows = [
                {
                    "ndvi_data_id": ndvi_record_id,
                    "farm_id": farm["id"],
                    "lat": px["lat"],
                    "lng": px["lng"],
                    "ndvi_value": px["ndvi_value"],
                }
                for px in result["pixels"]
            ]
            if pixel_rows:
                supabase.table("ndvi_pixels").insert(pixel_rows).execute()

            logger.info("NDVI updated for farm %s", farm["id"])
        except Exception as exc:
            logger.error("NDVI refresh failed for farm %s: %s", farm["id"], exc)


def start_scheduler():
    """Create and start the background scheduler."""
    scheduler = AsyncIOScheduler()

    # Daily weather refresh at 6:00 AM IST (00:30 UTC)
    scheduler.add_job(
        _refresh_weather,
        trigger=CronTrigger(hour=0, minute=30, timezone="Asia/Kolkata"),
        id="daily_weather_refresh",
        name="Daily weather data refresh (6:00 AM IST)",
        replace_existing=True,
    )

    # NDVI refresh every 5 days
    scheduler.add_job(
        _refresh_ndvi,
        trigger=IntervalTrigger(days=5),
        id="ndvi_refresh_5d",
        name="NDVI refresh every 5 days",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Background scheduler started.")
    return scheduler
