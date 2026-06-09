"""
GarminProvider — the REAL Garmin Activity API (Phase 5).
========================================================

Fetches the authenticated user's running activities, maps them into the canonical
DataFrame that scoring_core consumes (identical to MockProvider's shape), and
enriches each run with historical weather (Open-Meteo) from its start lat/lon+time.

>>> The endpoint paths and summary FIELD NAMES below follow Garmin's documented
    conventions but live behind the post-approval portal — VERIFY them against your
    granted Activity API docs before the first live run. They're all centralized at
    the top of this file so confirming them is a quick edit. This module is
    import-checked now and live-tested once credentials are granted.

History strategy: pull activities in <=24h windows back over HISTORY_DAYS. (The
alternative is Garmin's Backfill endpoint, which pushes results to a webhook —
switch to that once the app has a public HTTPS callback.)
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

import pandas as pd

from units import speed_to_pace

from .base import RunProvider

# --- Garmin Activity API (verify against portal docs) -----------------
ACTIVITIES_URL = "https://apis.garmin.com/wellness-api/rest/activities"
MAX_WINDOW_S = 24 * 60 * 60   # Garmin caps the activities pull window at 24h
HISTORY_DAYS = 90             # how far back to pull on first sync
RUN_TYPES = ("RUNNING", "TRAIL_RUNNING", "TREADMILL_RUNNING", "INDOOR_RUNNING")


class GarminProvider(RunProvider):
    def fetch_runs(self, user: dict) -> pd.DataFrame:
        # Imported lazily to avoid a circular import (auth -> db -> ... ).
        from ..auth import get_valid_access_token
        from ..weather import get_weather_provider

        token = get_valid_access_token(user["id"])
        summaries = self._pull_history(token)
        weather = get_weather_provider()

        rows = []
        for s in summaries:
            if not self._is_run(s):
                continue
            rows.append(self._to_row(s, weather))
        return pd.DataFrame(rows)

    # --- HTTP ---------------------------------------------------------
    def _pull_history(self, token: str) -> list[dict]:
        import httpx
        headers = {"Authorization": f"Bearer {token}"}
        now = int(time.time())
        start = now - HISTORY_DAYS * 24 * 60 * 60
        out: list[dict] = []
        with httpx.Client(timeout=30.0) as client:
            win_start = start
            while win_start < now:
                win_end = min(win_start + MAX_WINDOW_S, now)
                r = client.get(ACTIVITIES_URL, headers=headers, params={
                    "uploadStartTimeInSeconds": win_start,
                    "uploadEndTimeInSeconds": win_end,
                })
                if r.status_code == 200:
                    out.extend(r.json() or [])
                win_start = win_end
        return out

    # --- mapping ------------------------------------------------------
    @staticmethod
    def _is_run(s: dict) -> bool:
        t = str(s.get("activityType", "")).upper()
        return any(rt in t for rt in RUN_TYPES) or "RUN" in t

    @staticmethod
    def _to_row(s: dict, weather) -> dict:
        start_s = s.get("startTimeInSeconds")
        offset = s.get("startTimeOffsetInSeconds", 0) or 0
        local_dt = datetime.fromtimestamp((start_s or 0) + offset, tz=timezone.utc)
        start_iso = datetime.fromtimestamp(start_s, tz=timezone.utc).isoformat() if start_s else ""

        speed_mps = s.get("averageSpeedInMetersPerSecond")
        lat = s.get("startingLatitudeInDegree")
        lon = s.get("startingLongitudeInDegree")
        w = weather.get_weather(lat, lon, start_iso) or {}

        return {
            "activity_id": int(s.get("summaryId") or s.get("activityId") or start_s or 0),
            "date": local_dt.date().isoformat(),
            "condition": w.get("condition", "—"),
            "distance_km": (s.get("distanceInMeters") or 0) / 1000.0,
            "duration_min": (s.get("durationInSeconds") or 0) / 60.0,
            "pace_min_km": speed_to_pace(speed_mps) if speed_mps else None,
            "avg_hr": s.get("averageHeartRateInBeatsPerMinute"),
            "max_hr": s.get("maxHeartRateInBeatsPerMinute"),
            # Activity API summaries don't carry Training Effect; classifier treats NaN as 0.
            "anaerobic_te": s.get("anaerobicTrainingEffect"),
            "temp_c": w.get("temp_c"),
            "wind_kmh": w.get("wind_kmh"),
            "humidity_pct": w.get("humidity_pct"),
        }
