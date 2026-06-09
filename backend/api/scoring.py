"""
Scoring orchestrator — provider -> engine.
==========================================

Picks the configured RunProvider, fetches the user's runs, and runs them through
the shared scoring_core. The provider is responsible for delivering a DataFrame
already enriched with weather (mock: from weather_cache.json; garmin: via weather.py).
"""
from __future__ import annotations

from at_field_engine import EngineConfig
from scoring_core import score_runs_df

from .config import settings
from .providers.base import RunProvider
from .providers.mock_provider import MockProvider


def get_provider() -> RunProvider:
    if settings.data_provider == "garmin":
        from .providers.garmin_provider import GarminProvider
        return GarminProvider()
    return MockProvider()


def score_user_runs(user: dict) -> list[dict]:
    """Fetch + score every run for `user`. Returns scoring_core payloads."""
    df = get_provider().fetch_runs(user)
    return score_runs_df(df, EngineConfig())
