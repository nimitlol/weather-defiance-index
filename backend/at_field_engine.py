"""
A.T. FIELD — Weather Defiance Index :: data-science engine
==========================================================

Normalizes running pace against environmental stressors (heat, cold, wind,
humidity) to score an athlete's "Absolute Terror Field Resonance" — their
ability to hold pace while the elements try to break them.

Pure functions, no global state. Import any piece into Streamlit/FastAPI:

    from at_field_engine import summarize_run, generate_mock_run, EngineConfig
    df = generate_mock_run(scenario="berserk")
    print(summarize_run(df, baseline_pace=6.20))

Units (canonical, SI-ish):
    Actual_Pace  -> min/km        Temp        -> °C
    Heart_Rate   -> bpm           Wind_Speed  -> km/h (effective headwind exposure)
    Distance     -> km            Humidity    -> %

The Garmin adapter (garmin_adapter.py) converts Garmin's °F / mph into these.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Literal, Optional

import numpy as np
import pandas as pd

try:  # sklearn is optional — z-score detector works without it
    from sklearn.ensemble import IsolationForest
    _HAVE_SKLEARN = True
except Exception:  # pragma: no cover
    _HAVE_SKLEARN = False


# ====================================================================== #
# CONFIG
# ====================================================================== #
@dataclass(frozen=True)
class EngineConfig:
    """All tunable constants. Frozen so a run's scoring is reproducible."""

    # --- Baseline "perfect" condition ---
    base_temp_c: float = 10.0          # ideal running temperature
    comfort_low_c: float = 5.0         # no temp penalty inside [low, high]
    comfort_high_c: float = 15.0

    # --- Temperature penalty (min/km), quadratic outside the comfort band ---
    k_heat: float = 0.0022             # per (°C above comfort_high)^2
    k_cold: float = 0.0018             # per (°C below comfort_low)^2

    # --- Humidity (heat-index interaction): builds a "feels-like" temp ---
    humidity_ref_pct: float = 40.0     # humidity below this adds nothing
    k_humidity_feels: float = 0.10     # °C of feels-like per (T-20)*(RH-ref)/100

    # --- Wind penalty (min/km): mild quadratic to reflect aero drag ~ v^2 ---
    k_wind_lin: float = 0.0090         # per km/h
    k_wind_quad: float = 0.00060       # per (km/h)^2
    headwind_fraction: float = 0.55    # avg share of wind experienced as headwind

    # --- Resonance logistic: score = 100 / (1 + exp(k*(delta - center))) ---
    res_k: float = 2.60                # delta = adjusted_pace - baseline_pace
    res_center: float = 0.85           # calibrated: delta=0 -> ~90, delta=1.0 -> ~40

    # --- Status thresholds ---
    status_max_output: float = 85.0    # resonance >= -> MAXIMUM_OUTPUT
    status_collapse: float = 40.0      # resonance <  -> FIELD_COLLAPSE
    berserk_status_fraction: float = 0.12  # >= this share berserk -> CODE_BERSERK

    # --- Anomaly detector ---
    detector: Literal["zscore", "isolation_forest"] = "zscore"
    anomaly_window: int = 30           # rolling window (samples) for local baseline
    default_hr_max: float = 190.0      # athlete's physiological max; anchors the anaerobic zone
    anaerobic_frac_of_max: float = 0.88  # HR >= frac*HRmax counts as anaerobic zone
    fade_margin: float = 0.08          # speed this far below median = "fading" (decoupling)
    z_speed: float = 1.2               # alt fade trigger: speed z below -this
    iforest_contamination: float = 0.06


# ====================================================================== #
# 1. WEATHER PENALTY FACTOR
# ====================================================================== #
@dataclass(frozen=True)
class WPFBreakdown:
    """Penalty in min/km, decomposed so each stressor is auditable. Components sum to total."""
    total: float
    temperature: float
    humidity: float
    wind: float
    feels_like_c: float

    def as_dict(self) -> dict:
        return {k: round(v, 4) for k, v in asdict(self).items()}


def _temp_penalty(temp_c: float, cfg: EngineConfig) -> float:
    """Quadratic penalty for leaving the [comfort_low, comfort_high] band."""
    if temp_c > cfg.comfort_high_c:
        return cfg.k_heat * (temp_c - cfg.comfort_high_c) ** 2
    if temp_c < cfg.comfort_low_c:
        return cfg.k_cold * (cfg.comfort_low_c - temp_c) ** 2
    return 0.0


def _feels_like(temp_c: float, humidity_pct: float, cfg: EngineConfig) -> float:
    """Heat-index style: humidity only bites when it's already warm, because it's
    evaporative cooling that's being suppressed. Below ~20°C it does ~nothing."""
    warm = max(0.0, temp_c - 20.0)
    humid = max(0.0, humidity_pct - cfg.humidity_ref_pct)
    return temp_c + cfg.k_humidity_feels * warm * humid / 10.0


def compute_wpf(
    temp_c: float, humidity_pct: float, wind_kmh: float, cfg: EngineConfig = EngineConfig()
) -> WPFBreakdown:
    """Weather Penalty Factor — how much slower (min/km) these conditions make
    a given effort feel, relative to the 10°C / 0% / 0 km/h baseline.

    Humidity is reported as the *extra* heat penalty it causes (feels-like minus
    dry), so temperature + humidity + wind sum exactly to total.
    """
    dry_temp_pen = _temp_penalty(temp_c, cfg)
    feels = _feels_like(temp_c, humidity_pct, cfg)
    wet_temp_pen = _temp_penalty(feels, cfg)

    temp_component = dry_temp_pen
    humidity_component = max(0.0, wet_temp_pen - dry_temp_pen)

    head = max(0.0, wind_kmh) * cfg.headwind_fraction
    wind_component = cfg.k_wind_lin * head + cfg.k_wind_quad * head ** 2

    total = temp_component + humidity_component + wind_component
    return WPFBreakdown(total, temp_component, humidity_component, wind_component, feels)


def weather_adjusted_pace(actual_pace: float, wpf_total: float) -> float:
    """Adjusted_Pace = Actual_Pace - WPF.

    Subtracting the penalty credits the runner: in bad weather a 6:30 effort is
    'really' a faster pace, so the weather-neutralized number is lower (quicker).
    """
    return actual_pace - wpf_total


def score_conditions(
    actual_pace: float,
    temp_c: float,
    humidity_pct: float,
    wind_kmh: float,
    baseline_pace: float,
    cfg: EngineConfig = EngineConfig(),
) -> tuple[WPFBreakdown, float, float]:
    """Core scoring path shared by time-series and aggregate callers.
    Returns (wpf_breakdown, weather_adjusted_pace, resonance_score)."""
    wpf = compute_wpf(temp_c, humidity_pct, wind_kmh, cfg)
    adjusted = weather_adjusted_pace(actual_pace, wpf.total)
    resonance = resonance_score(adjusted, baseline_pace, cfg)
    return wpf, adjusted, resonance


# ====================================================================== #
# 2. A.T. FIELD RESONANCE SCORE
# ====================================================================== #
def resonance_score(adjusted_pace: float, baseline_pace: float, cfg: EngineConfig = EngineConfig()) -> float:
    """0–100. Compares weather-neutralized pace to the athlete's perfect-day baseline.

    delta = adjusted_pace - baseline_pace  (min/km; negative = beat baseline)
      delta <= 0   -> ~100  (held/beat baseline despite the elements: AT field intact)
      delta ~ +1.0 -> ~40   (dropped far more than weather explains: field collapse)
    Smooth logistic so there are no cliff edges in the UI.
    """
    delta = adjusted_pace - baseline_pace
    score = 100.0 / (1.0 + np.exp(cfg.res_k * (delta - cfg.res_center)))
    return float(np.clip(score, 0.0, 100.0))


# ====================================================================== #
# 3. RECOVERY / COOLDOWN DETECTOR  (Code: Berserk vs Signal Lost)
# ====================================================================== #
def detect_anomalies(
    df: pd.DataFrame, cfg: EngineConfig = EngineConfig(), hr_max: Optional[float] = None
) -> pd.DataFrame:
    """Label each sample NORMAL / BERSERK / SIGNAL_LOST from HR-vs-pace decoupling.

      BERSERK     -> HR in the anaerobic zone while speed holds/rises
                     (Code: Berserk — maximum anaerobic output, defying the body).
      SIGNAL_LOST -> HR in the anaerobic zone but speed collapses
                     (cardiac decoupling / exhaustion — the field is failing).

    The anaerobic zone is anchored to the athlete's *physiological* HRmax
    (`hr_max`, else cfg.default_hr_max) — NOT this run's observed max, so an easy
    aerobic run that never reaches the zone correctly yields zero anomalies.
    "Holding vs fading" is decided by speed relative to the run median (a robust
    decoupling signal that survives sustained plateaus, unlike a centered z-score).

    Detector defaults to this rule; set cfg.detector='isolation_forest' to also
    require an unsupervised sklearn outlier flag (intersected with the zone gate).

    Returns a copy of df with added columns: speed_kmh, z_speed, anomaly_label.
    """
    out = df.copy().reset_index(drop=True)
    out["speed_kmh"] = 60.0 / out["Actual_Pace"].replace(0, np.nan)
    hrmax = float(hr_max if hr_max is not None else cfg.default_hr_max)

    w = max(5, min(cfg.anomaly_window, max(5, len(out) // 3)))
    sp_mu = out["speed_kmh"].rolling(w, min_periods=max(3, w // 2), center=True).mean()
    sp_sd = out["speed_kmh"].rolling(w, min_periods=max(3, w // 2), center=True).std()
    out["z_speed"] = ((out["speed_kmh"] - sp_mu) / sp_sd.replace(0, np.nan)).fillna(0.0)

    in_anaerobic = out["Heart_Rate"] >= cfg.anaerobic_frac_of_max * hrmax
    median_speed = out["speed_kmh"].median()
    fading = (out["speed_kmh"] < median_speed * (1.0 - cfg.fade_margin)) | (out["z_speed"] < -cfg.z_speed)

    gate = in_anaerobic
    if cfg.detector == "isolation_forest" and _HAVE_SKLEARN and len(out) >= 20:
        feats = out[["Heart_Rate", "speed_kmh"]].bfill().ffill()
        feats = (feats - feats.mean()) / feats.std(ddof=0).replace(0, 1)
        flagged = (
            IsolationForest(contamination=cfg.iforest_contamination, random_state=0)
            .fit_predict(feats.values) == -1
        )
        gate = in_anaerobic & flagged

    label = np.full(len(out), "NORMAL", dtype=object)
    label[(gate & ~fading).values] = "BERSERK"       # anaerobic & holding/surging
    label[(gate & fading).values] = "SIGNAL_LOST"     # anaerobic & decoupling
    out["anomaly_label"] = label
    return out


def anomaly_summary(labeled: pd.DataFrame) -> dict:
    n = len(labeled)
    counts = labeled["anomaly_label"].value_counts().to_dict()
    return {
        "berserk_fraction": round(counts.get("BERSERK", 0) / n, 4) if n else 0.0,
        "signal_lost_fraction": round(counts.get("SIGNAL_LOST", 0) / n, 4) if n else 0.0,
        "berserk_samples": int(counts.get("BERSERK", 0)),
        "signal_lost_samples": int(counts.get("SIGNAL_LOST", 0)),
    }


# ====================================================================== #
# STATUS CLASSIFICATION
# ====================================================================== #
def classify_status(resonance: float, berserk_fraction: float, cfg: EngineConfig = EngineConfig()) -> str:
    """Map the run to a single NERV-issue status code."""
    if berserk_fraction >= cfg.berserk_status_fraction:
        return "CODE_BERSERK"
    if resonance >= cfg.status_max_output:
        return "MAXIMUM_OUTPUT"
    if resonance < cfg.status_collapse:
        return "FIELD_COLLAPSE"
    return "STANDARD_OPERATIONS"


# ====================================================================== #
# 4a. MOCK DATA GENERATOR
# ====================================================================== #
def generate_mock_run(
    *,
    minutes: int = 40,
    sample_seconds: int = 5,
    base_pace: float = 6.2,
    temp_c: float = 10.0,
    humidity_pct: float = 45.0,
    wind_kmh: float = 5.0,
    max_hr: int = 188,
    scenario: Literal["clean", "berserk", "signal_lost", "brutal_heat"] = "clean",
    seed: Optional[int] = 7,
) -> pd.DataFrame:
    """Generate one run's time-series: Timestamp, Distance, Actual_Pace,
    Heart_Rate, Temp, Wind_Speed, Humidity.

    Scenarios inject the patterns the detector should catch:
      clean       — steady aerobic effort
      berserk     — a mid-run anaerobic surge (HR + speed both spike)
      signal_lost — late-run blow-up (HR pinned, pace collapses)
      brutal_heat — punishing heat/humidity overlaid on a steady effort
    """
    rng = np.random.default_rng(seed)
    n = max(1, (minutes * 60) // sample_seconds)
    t = np.arange(n)
    ts = pd.date_range("2026-06-03T19:10:00", periods=n, freq=f"{sample_seconds}s")

    if scenario == "brutal_heat":
        temp_c, humidity_pct, wind_kmh = max(temp_c, 30.0), max(humidity_pct, 75.0), max(wind_kmh, 12.0)

    pace = base_pace + rng.normal(0, 0.06, n) + 0.10 * np.sin(t / (n / 4))  # gentle drift
    hr_drift = np.linspace(0, 9, n)                                          # cardiac drift
    hr = 0.78 * max_hr + hr_drift + rng.normal(0, 2.0, n)

    seg = slice(int(n * 0.45), int(n * 0.60))
    if scenario == "berserk":            # surge: faster pace + anaerobic HR
        pace[seg] -= rng.uniform(0.9, 1.3)
        hr[seg] += rng.uniform(22, 30)
    elif scenario == "signal_lost":      # blow-up: HR pinned, pace falls apart
        tail = slice(int(n * 0.80), n)
        pace[tail] += np.linspace(0.6, 2.4, n - int(n * 0.80))
        hr[tail] += np.linspace(14, 24, n - int(n * 0.80))

    hr = np.clip(hr, 90, max_hr + 2)
    pace = np.clip(pace, 2.8, 12.0)
    speed_kmh = 60.0 / pace
    distance = np.cumsum(speed_kmh * (sample_seconds / 3600.0))

    return pd.DataFrame({
        "Timestamp": ts,
        "Distance": np.round(distance, 4),
        "Actual_Pace": np.round(pace, 3),
        "Heart_Rate": np.round(hr).astype(int),
        "Temp": round(temp_c, 1),
        "Wind_Speed": round(wind_kmh, 1),
        "Humidity": round(humidity_pct, 1),
    })


# ====================================================================== #
# 4b. RUN SUMMARY  ->  clean JSON
# ====================================================================== #
def summarize_run(
    df: pd.DataFrame,
    baseline_pace: float,
    cfg: EngineConfig = EngineConfig(),
    hr_max: Optional[float] = None,
) -> dict:
    """Reduce one run's time-series into the app's output contract.

    df must contain: Actual_Pace, Heart_Rate, Temp, Wind_Speed, Humidity.
    baseline_pace: athlete's average pace on a perfect, stress-free day (min/km).
    hr_max: athlete's physiological max HR (anchors the anaerobic zone).
    """
    avg_actual = float(df["Actual_Pace"].mean())
    temp, wind, hum = float(df["Temp"].mean()), float(df["Wind_Speed"].mean()), float(df["Humidity"].mean())

    wpf, avg_adjusted, resonance = score_conditions(avg_actual, temp, hum, wind, baseline_pace, cfg)

    labeled = detect_anomalies(df, cfg, hr_max=hr_max)
    anomalies = anomaly_summary(labeled)
    status = classify_status(resonance, anomalies["berserk_fraction"], cfg)

    return {
        "avg_actual_pace": round(avg_actual, 3),
        "avg_weather_adjusted_pace": round(avg_adjusted, 3),
        "weather_penalty_factor": round(wpf.total, 3),
        "at_field_resonance_score": round(resonance, 1),
        "status_code": status,
        # --- supporting detail (handy for the dashboard, ignore if unused) ---
        "baseline_pace": round(baseline_pace, 3),
        "wpf_breakdown": wpf.as_dict(),
        "conditions": {"temp_c": round(temp, 1), "humidity_pct": round(hum, 1), "wind_kmh": round(wind, 1)},
        "anomalies": anomalies,
    }


def estimate_baseline_pace(historical_adjusted_paces, quantile: float = 0.25) -> float:
    """Estimate the perfect-day baseline from history: a strong-but-typical day,
    i.e. a low quantile of weather-adjusted paces (faster = lower min/km)."""
    arr = np.asarray(list(historical_adjusted_paces), dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        raise ValueError("no historical paces provided")
    return float(np.quantile(arr, quantile))


# ====================================================================== #
# DEMO
# ====================================================================== #
if __name__ == "__main__":
    cfg = EngineConfig()
    for scenario in ("clean", "berserk", "signal_lost", "brutal_heat"):
        run = generate_mock_run(scenario=scenario)
        result = summarize_run(run, baseline_pace=6.20, cfg=cfg)
        print(f"\n=== scenario: {scenario} ===")
        print(json.dumps(result, indent=2))
