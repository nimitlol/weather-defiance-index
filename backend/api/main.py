"""
FastAPI app entry point.
========================

Run (from the backend/ directory so the engine modules are importable):

    cd backend
    uvicorn api.main:app --reload --port 8000

In dev (DATA_PROVIDER=mock) the login flow is faked and your real fitness-coach
data flows through the full stack. Set DATA_PROVIDER=garmin + real credentials
for production once Garmin Developer Program access is granted.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from .config import settings
from .db import init_db
from .routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="A.T. Field API", lifespan=lifespan)

# Signed, HTTP-only session cookie (holds the logged-in user id).
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    session_cookie=settings.session_cookie,
    same_site="lax",
    https_only=False,  # dev over http; set True behind TLS in production
)

# The web app calls us cross-origin in dev; allow credentials so the cookie rides along.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/api/health")
def health():
    return {"ok": True, "data_provider": settings.data_provider}
