"""
Unit conversions — Garmin's imperial readings -> the engine's canonical units.
Shared by garmin_adapter.py (CLI) and the API providers so there's one source
of truth for the conversions.

Canonical engine units: °C, km/h, min/km.
"""
from __future__ import annotations


def f_to_c(f: float) -> float:
    """Fahrenheit -> Celsius."""
    return (f - 32.0) * 5.0 / 9.0


def mph_to_kmh(mph: float) -> float:
    """Miles/hour -> kilometres/hour."""
    return mph * 1.60934


def speed_to_pace(mps: float) -> float:
    """Metres/second -> pace in min/km."""
    return 1000.0 / mps / 60.0
