"""
HTTP routes — auth + runs.
==========================

  GET  /api/auth/garmin/start     -> begin login (mock: instant; garmin: 302 to Garmin)
  GET  /api/auth/garmin/callback  -> OAuth callback (garmin only)
  POST /api/auth/logout           -> clear session
  GET  /api/me                    -> auth status for the frontend gate
  GET  /api/runs                  -> the logged-in user's scored runs (cached)
  GET  /api/runs/{activity_id}    -> a single scored run
  POST /api/sync                  -> re-fetch + re-score from the provider
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from . import auth
from .config import settings
from .db import delete_user, get_db, get_scored_run, get_scored_runs, replace_scored_runs
from .scoring import score_user_runs

router = APIRouter(prefix="/api")


def _sync_user(user: dict) -> int:
    """Fetch + score the user's runs and replace their cache. Returns run count."""
    payloads = score_user_runs(user)
    with get_db() as con:
        replace_scored_runs(con, user["id"], payloads)
    return len(payloads)


# --- auth -------------------------------------------------------------
@router.get("/auth/garmin/start")
def garmin_start(request: Request):
    if settings.is_mock:
        user = auth.mock_login()
        auth.set_session_user(request, user["id"])
        _sync_user(user)  # warm the cache so the dashboard has data on first load
        return RedirectResponse(url=settings.web_origin, status_code=302)
    # real Garmin: hand off to Garmin's consent page (Phase 5)
    return RedirectResponse(url=auth.build_authorize_url(request), status_code=302)


@router.get("/auth/garmin/callback")
def garmin_callback(request: Request, code: str = "", state: str = ""):
    if settings.is_mock:
        return RedirectResponse(url=settings.web_origin, status_code=302)
    user = auth.handle_callback(request, code, state)
    auth.set_session_user(request, user["id"])
    _sync_user(user)
    return RedirectResponse(url=settings.web_origin, status_code=302)


@router.post("/auth/logout")
def logout(request: Request):
    """End the session but keep the user's stored data."""
    auth.clear_session(request)
    return {"ok": True}


@router.post("/auth/disconnect")
def disconnect(request: Request, user: dict = Depends(auth.require_user)):
    """Revoke Garmin access and delete the user's stored tokens + runs."""
    auth.revoke_garmin_access(user["id"])  # best-effort; no-op in mock
    with get_db() as con:
        delete_user(con, user["id"])
    auth.clear_session(request)
    return {"ok": True}


@router.get("/me")
def me(request: Request):
    uid = auth.current_user_id(request)
    if uid is None:
        return {"authenticated": False}
    with get_db() as con:
        from .db import get_user
        user = get_user(con, uid)
    if user is None:
        auth.clear_session(request)
        return {"authenticated": False}
    return {
        "authenticated": True,
        "garmin_user_id": user["garmin_user_id"],
        "display_name": user["display_name"],
    }


# --- runs -------------------------------------------------------------
@router.get("/runs")
def list_runs(user: dict = Depends(auth.require_user)):
    with get_db() as con:
        return get_scored_runs(con, user["id"])


@router.get("/runs/{activity_id}")
def run_detail(activity_id: int, user: dict = Depends(auth.require_user)):
    with get_db() as con:
        run = get_scored_run(con, user["id"], activity_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run


@router.post("/sync")
def sync(user: dict = Depends(auth.require_user)):
    count = _sync_user(user)
    return {"ok": True, "runs": count}
