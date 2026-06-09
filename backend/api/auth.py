"""
Auth — session management + Garmin OAuth 2.0 PKCE.
==================================================

Two modes, chosen by settings.data_provider:

  mock   -> /auth/garmin/start logs in a fixed dev user instantly (no Garmin).
  garmin -> real OAuth 2.0 PKCE against Garmin's endpoints (Phase 5).

The session is a signed cookie holding `user_id`. Real tokens are encrypted at
rest (see db + crypto).

>>> ENDPOINTS / SCOPES below are from Garmin's public OAuth2-PKCE spec. The
    Activity-specific details live behind the post-approval portal — VERIFY the
    scope value(s) and the user-id endpoint against your granted docs before the
    first live run. Everything is centralized here so that's a one-line change.
"""
from __future__ import annotations

import base64
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, Request

from .config import settings
from .db import get_db, get_tokens, get_user, save_tokens, upsert_user

# --- Garmin endpoints (verify against portal docs) --------------------
AUTHORIZE_URL = "https://apis.garmin.com/tools/oauth2/authorizeUser"
TOKEN_URL = "https://diauth.garmin.com/di-oauth2-service/oauth/token"
USER_ID_URL = "https://apis.garmin.com/wellness-api/rest/user/id"
USER_REGISTRATION_URL = "https://apis.garmin.com/wellness-api/rest/user/registration"
# Scope(s) the Activity API requires — confirm in the portal (may be empty).
OAUTH_SCOPE = ""

REFRESH_BUFFER = timedelta(minutes=5)  # refresh if the token expires within this

MOCK_GARMIN_USER_ID = "mock-dev-user"
MOCK_DISPLAY_NAME = "DEV PILOT"


# --- session helpers --------------------------------------------------
def set_session_user(request: Request, user_id: int) -> None:
    request.session["user_id"] = user_id


def clear_session(request: Request) -> None:
    request.session.clear()


def current_user_id(request: Request) -> int | None:
    return request.session.get("user_id")


def require_user(request: Request) -> dict:
    """FastAPI dependency: returns the logged-in user row or raises 401."""
    uid = current_user_id(request)
    if uid is None:
        raise HTTPException(status_code=401, detail="not authenticated")
    with get_db() as con:
        user = get_user(con, uid)
    if user is None:
        clear_session(request)
        raise HTTPException(status_code=401, detail="user not found")
    return user


# --- mock login -------------------------------------------------------
def mock_login() -> dict:
    """Create/fetch the fixed dev user and store placeholder tokens. Returns user row."""
    expires = (datetime.now(timezone.utc) + timedelta(days=90)).isoformat()
    with get_db() as con:
        user = upsert_user(con, MOCK_GARMIN_USER_ID, MOCK_DISPLAY_NAME)
        save_tokens(con, user["id"], "mock-access", "mock-refresh", expires, "activity:read")
    return user


# --- PKCE helpers -----------------------------------------------------
def _new_verifier() -> str:
    return base64.urlsafe_b64encode(secrets.token_bytes(48)).rstrip(b"=").decode()


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def _expiry_iso(expires_in: int | None) -> str:
    secs = int(expires_in or 0)
    return (datetime.now(timezone.utc) + timedelta(seconds=secs)).isoformat()


# --- real Garmin OAuth 2.0 PKCE (Phase 5) -----------------------------
def build_authorize_url(request: Request) -> str:
    """Build Garmin's authorize URL; stash PKCE verifier + state in the session."""
    if not settings.garmin_client_id:
        raise HTTPException(status_code=500, detail="GARMIN_CLIENT_ID not configured")
    verifier = _new_verifier()
    state = secrets.token_urlsafe(24)
    request.session["pkce_verifier"] = verifier
    request.session["oauth_state"] = state
    params = {
        "response_type": "code",
        "client_id": settings.garmin_client_id,
        "redirect_uri": settings.oauth_redirect_uri,
        "code_challenge": _challenge(verifier),
        "code_challenge_method": "S256",
        "state": state,
    }
    if OAUTH_SCOPE:
        params["scope"] = OAUTH_SCOPE
    return f"{AUTHORIZE_URL}?{urlencode(params)}"


def handle_callback(request: Request, code: str, state: str) -> dict:
    """Exchange the auth code for tokens, resolve the Garmin user, store tokens."""
    expected_state = request.session.pop("oauth_state", None)
    verifier = request.session.pop("pkce_verifier", None)
    if not code or not expected_state or state != expected_state or not verifier:
        raise HTTPException(status_code=400, detail="invalid OAuth state/code")

    token = _post_token({
        "grant_type": "authorization_code",
        "code": code,
        "client_id": settings.garmin_client_id,
        "client_secret": settings.garmin_client_secret,
        "code_verifier": verifier,
        "redirect_uri": settings.oauth_redirect_uri,
    })
    access = token["access_token"]
    refresh = token.get("refresh_token", "")
    garmin_user_id = _fetch_user_id(access)

    with get_db() as con:
        user = upsert_user(con, garmin_user_id, garmin_user_id)
        save_tokens(con, user["id"], access, refresh,
                    _expiry_iso(token.get("expires_in")), token.get("scope"))
    return user


def get_valid_access_token(user_id: int) -> str:
    """Return a non-expired access token, refreshing if near expiry."""
    with get_db() as con:
        tokens = get_tokens(con, user_id)
    if not tokens:
        raise HTTPException(status_code=401, detail="no garmin tokens for user")
    if settings.is_mock:
        return tokens["access_token"]

    expires_at = datetime.fromisoformat(tokens["expires_at"])
    if datetime.now(timezone.utc) < expires_at - REFRESH_BUFFER:
        return tokens["access_token"]
    return _refresh(user_id, tokens["refresh_token"])


def _refresh(user_id: int, refresh_token: str) -> str:
    token = _post_token({
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": settings.garmin_client_id,
        "client_secret": settings.garmin_client_secret,
    })
    access = token["access_token"]
    with get_db() as con:
        save_tokens(con, user_id, access, token.get("refresh_token", refresh_token),
                    _expiry_iso(token.get("expires_in")), token.get("scope"))
    return access


def revoke_garmin_access(user_id: int) -> None:
    """Best-effort: deregister the user with Garmin so the grant is revoked.

    No-op in mock mode. Failures are swallowed — local deletion proceeds regardless.
    """
    if settings.is_mock:
        return
    try:
        token = get_valid_access_token(user_id)
        httpx.delete(USER_REGISTRATION_URL,
                     headers={"Authorization": f"Bearer {token}"}, timeout=15.0)
    except Exception:
        pass


def _post_token(data: dict) -> dict:
    """POST to Garmin's token endpoint (form-encoded) and return the JSON body."""
    resp = httpx.post(
        TOKEN_URL, data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=20.0,
    )
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Garmin token error: {resp.text}")
    return resp.json()


def _fetch_user_id(access_token: str) -> str:
    """Resolve Garmin's stable per-user id (used as our users.garmin_user_id)."""
    resp = httpx.get(USER_ID_URL, headers={"Authorization": f"Bearer {access_token}"}, timeout=20.0)
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Garmin user-id error: {resp.text}")
    return str(resp.json().get("userId"))
