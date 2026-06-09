"""
Settings — env-driven, with dev-friendly defaults.
===================================================

Everything that differs between "dev against mock data" and "production against
real Garmin" lives here. The two provider seams (DATA_PROVIDER, WEATHER_PROVIDER)
are what flip the app from mock to real once Garmin access is granted.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent          # backend/api
BACKEND_DIR = HERE.parent                        # backend


def _env(key: str, default: str) -> str:
    return os.environ.get(key, default)


@dataclass(frozen=True)
class Settings:
    # --- which implementations to use (the mock <-> real Garmin switch) ---
    data_provider: str = _env("DATA_PROVIDER", "mock")          # mock | garmin
    weather_provider: str = _env("WEATHER_PROVIDER", "garmin_unofficial")  # garmin_unofficial | openmeteo | none

    # --- storage ---
    db_path: str = _env("DB_PATH", str(BACKEND_DIR / "atfield.db"))

    # --- sessions ---
    # NOTE: override SESSION_SECRET in production; this default is dev-only.
    session_secret: str = _env("SESSION_SECRET", "dev-insecure-change-me")
    session_cookie: str = _env("SESSION_COOKIE", "atfield_session")

    # --- token encryption at rest (Fernet key; empty = plaintext, dev only) ---
    token_enc_key: str = _env("TOKEN_ENC_KEY", "")

    # --- web app (CORS + post-login redirect) ---
    web_origin: str = _env("WEB_ORIGIN", "http://localhost:5173")

    # --- Garmin OAuth 2.0 PKCE (only needed when data_provider == "garmin") ---
    garmin_client_id: str = _env("GARMIN_CLIENT_ID", "")
    garmin_client_secret: str = _env("GARMIN_CLIENT_SECRET", "")
    oauth_redirect_uri: str = _env("OAUTH_REDIRECT_URI", "http://localhost:8000/api/auth/garmin/callback")

    @property
    def is_mock(self) -> bool:
        return self.data_provider == "mock"


settings = Settings()
