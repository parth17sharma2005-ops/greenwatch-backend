import os

import requests
from dotenv import load_dotenv

load_dotenv()

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")


def fetch_weather(lat: float, lng: float) -> dict:
    """
    Fetch current weather data from OpenWeather API.

    Returns dict with: temperature, humidity, rainfall, wind_speed,
                       cloud_coverage, pressure
    """
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "lat": lat,
        "lon": lng,
        "appid": OPENWEATHER_API_KEY,
        "units": "metric",
    }

    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    # Rain field is optional — may be absent entirely
    rainfall = 0.0
    if "rain" in data:
        rainfall = data["rain"].get("1h", 0.0)

    return {
        "temperature": data["main"]["temp"],
        "humidity": data["main"]["humidity"],
        "rainfall": rainfall,
        "wind_speed": data["wind"]["speed"],
        "cloud_coverage": data["clouds"]["all"],
        "pressure": data["main"]["pressure"],
    }
