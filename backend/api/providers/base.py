"""
RunProvider — the data-source seam.
===================================

Every provider returns a DataFrame in the SAME shape, so scoring_core.score_runs_df
can consume it unchanged. Swapping the mock provider for the real Garmin provider
is therefore a config change, not a code change downstream.

Required output columns (canonical engine units):
    activity_id   int
    date          str  (YYYY-MM-DD)
    condition     str  (weather text, "—" if unknown)
    distance_km   float
    duration_min  float
    pace_min_km   float
    avg_hr        float/int (nullable)
    max_hr        float/int (nullable)
    anaerobic_te  float (nullable -> treated as 0)
    aerobic_te    float (optional)
    temp_c        float (NaN if no weather -> run scored has_weather=False)
    wind_kmh      float (NaN if no weather)
    humidity_pct  float (NaN if no weather)
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class RunProvider(ABC):
    """Fetches an athlete's runs and returns them in scoring_core's input shape."""

    @abstractmethod
    def fetch_runs(self, user: dict) -> pd.DataFrame:
        """Return all of `user`'s runs as a DataFrame (see module docstring for columns).

        `user` is a row dict from the users table (id, garmin_user_id, ...).
        """
        raise NotImplementedError
