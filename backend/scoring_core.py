"""
Scoring core — the single source of truth for the dashboard's per-run payload.
=============================================================================

Takes a DataFrame of runs (in canonical engine units) and returns one
engine-shaped payload per run: weather-scored (A.T. Field resonance) and
session-classified (SPEED / BASE / RECOVERY).

This is deliberately data-source agnostic. Whoever produces the DataFrame —
the CLI adapter reading garmin.db, or an API provider fetching live Garmin
data — gets identical output. Required columns:

    activity_id, date, condition, distance_km, duration_min, pace_min_km,
    avg_hr, max_hr, anaerobic_te,
    temp_c, wind_kmh, humidity_pct   (may be NaN -> run scored has_weather=False)

The session classifier additionally uses aerobic_te if present (optional).
"""
from __future__ import annotations

import pandas as pd

from at_field_engine import (
    estimate_baseline_pace, score_conditions, classify_status, EngineConfig,
)
from session_classifier import SessionClassifier, ClassifierConfig


def score_runs_df(df: pd.DataFrame, cfg: EngineConfig = EngineConfig()) -> list[dict]:
    """One engine-shaped payload per run (weather-scored + session-classified).

    The athlete's baseline pace is derived from this DataFrame's weather-bearing
    runs, so each athlete is scored against their own perfect-day pace.
    """
    df = df.copy()

    # session classification uses every run (weather not required)
    clf = SessionClassifier(ClassifierConfig()).fit(df)
    sessions = clf.classify(df)
    df = df.join(sessions)

    # baseline from runs that HAVE weather (need adjusted pace)
    weathered = df.dropna(subset=["temp_c", "wind_kmh", "humidity_pct"]).copy()
    adj = []
    for _, r in weathered.iterrows():
        _, a, _ = score_conditions(r.pace_min_km, r.temp_c, r.humidity_pct, r.wind_kmh, 6.5, cfg)
        adj.append(a)
    baseline = estimate_baseline_pace(adj) if adj else float(df["pace_min_km"].median())

    payloads = []
    for _, r in df.iterrows():
        has_weather = pd.notna(r.temp_c) and pd.notna(r.wind_kmh) and pd.notna(r.humidity_pct)
        common = {
            "activity_id": int(r.activity_id),
            "date": r.date,
            "condition": r.condition,
            "distance_km": round(float(r.distance_km), 2),
            "duration_min": round(float(r.duration_min), 0),
            "avg_actual_pace": round(float(r.pace_min_km), 3),
            "heart_rate": int(r.avg_hr) if pd.notna(r.avg_hr) else None,
            "max_hr": int(r.max_hr) if pd.notna(r.max_hr) else None,
            "anaerobic_te": round(float(r.anaerobic_te or 0), 1),
            "session_type": r.session_type,
            "intensity_index": int(r.intensity_index),
            "session_confidence": r.session_confidence,
            "session_rationale": r.session_rationale,
        }
        if has_weather:
            wpf, adjusted, resonance = score_conditions(
                r.pace_min_km, r.temp_c, r.humidity_pct, r.wind_kmh, baseline, cfg)
            common.update({
                "avg_weather_adjusted_pace": round(adjusted, 3),
                "weather_penalty_factor": round(wpf.total, 3),
                "at_field_resonance_score": round(resonance, 1),
                "status_code": classify_status(resonance, 0.0, cfg),
                "baseline_pace": round(baseline, 3),
                "wpf_breakdown": wpf.as_dict(),
                "conditions": {"temp_c": round(r.temp_c, 1), "humidity_pct": int(r.humidity_pct), "wind_kmh": round(r.wind_kmh, 1)},
                "has_weather": True,
            })
        else:
            common.update({"has_weather": False})
        payloads.append(common)
    return payloads
