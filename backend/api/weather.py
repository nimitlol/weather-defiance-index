"""
Weather providers — per-run conditions for scoring.
====================================================

The official Garmin Activity API gives GPS + timestamps but not the tidy weather
block the unofficial lib exposes. So for production we derive weather ourselves
from the run's start lat/lon + start time via Open-Meteo's free historical archive
(no API key). Output is already in the engine's canonical units (°C, %, km/h).

Pluggable via settings.weather_provider:
  openmeteo          -> OpenMeteoWeather (production; needs lat/lon/time)
  garmin_unofficial  -> handled upstream by weather_cache.json (dev/mock); here a no-op
  none               -> NoWeather (runs scored has_weather=False)

A small in-process cache avoids re-querying the same point-in-time.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

import httpx

from .config import settings

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


class WeatherProvider(ABC):
    @abstractmethod
    def get_weather(self, lat: float, lon: float, start_time: str) -> dict | None:
        """Return {temp_c, humidity_pct, wind_kmh, condition} or None if unavailable.

        start_time is an ISO-8601 timestamp (the run's start).
        """
        raise NotImplementedError


class NoWeather(WeatherProvider):
    def get_weather(self, lat, lon, start_time):
        return None


class OpenMeteoWeather(WeatherProvider):
    """Historical weather for a point-in-time from Open-Meteo's archive API."""

    def __init__(self, timeout: float = 15.0):
        self._timeout = timeout
        self._cache: dict[tuple, dict | None] = {}

    def get_weather(self, lat: float, lon: float, start_time: str) -> dict | None:
        if lat is None or lon is None or not start_time:
            return None
        dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        date = dt.date().isoformat()
        key = (round(lat, 3), round(lon, 3), date, dt.hour)
        if key in self._cache:
            return self._cache[key]

        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": date,
            "end_date": date,
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "wind_speed_unit": "kmh",
            "timezone": "auto",
        }
        try:
            r = httpx.get(ARCHIVE_URL, params=params, timeout=self._timeout)
            r.raise_for_status()
            hourly = r.json().get("hourly", {})
            result = self._nearest_hour(hourly, dt)
        except Exception:
            result = None
        self._cache[key] = result
        return result

    @staticmethod
    def _nearest_hour(hourly: dict, dt: datetime) -> dict | None:
        times = hourly.get("time") or []
        if not times:
            return None
        # archive times are local "YYYY-MM-DDTHH:MM"; match the run's hour of day
        target = dt.hour
        idx = min(
            range(len(times)),
            key=lambda i: abs(datetime.fromisoformat(times[i]).hour - target),
        )

        def at(field):
            arr = hourly.get(field) or []
            return arr[idx] if idx < len(arr) else None

        temp = at("temperature_2m")
        hum = at("relative_humidity_2m")
        wind = at("wind_speed_10m")
        if temp is None and hum is None and wind is None:
            return None
        return {
            "temp_c": temp,
            "humidity_pct": hum,
            "wind_kmh": wind,
            "condition": "—",  # archive API has no text condition
        }


def get_weather_provider() -> WeatherProvider:
    if settings.weather_provider == "openmeteo":
        return OpenMeteoWeather()
    return NoWeather()


if __name__ == "__main__":
    # Quick manual check: London, midday on a past date.
    wp = OpenMeteoWeather()
    print(wp.get_weather(51.5072, -0.1276, "2024-06-01T12:00:00"))
