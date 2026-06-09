"""
SQLite storage — lightweight, single-file, fine for "me + a few friends".
=========================================================================

Three tables:
  users         — one row per Garmin account that has logged in
  garmin_tokens — that user's OAuth access/refresh tokens (1:1 with users)
  scored_runs   — cache of the engine-scored payload per (user, activity)

The scored_runs cache means /api/runs is a cheap DB read; scoring/fetching only
happens on /api/sync. payload_json holds the exact scoring_core output object.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from .config import settings
from .crypto import decrypt, encrypt

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    garmin_user_id  TEXT UNIQUE NOT NULL,
    display_name    TEXT,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS garmin_tokens (
    user_id         INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    access_token    TEXT NOT NULL,
    refresh_token   TEXT NOT NULL,
    expires_at      TEXT NOT NULL,
    scope           TEXT,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scored_runs (
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    activity_id     INTEGER NOT NULL,
    date            TEXT,
    payload_json    TEXT NOT NULL,
    scored_at       TEXT NOT NULL,
    PRIMARY KEY (user_id, activity_id)
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    con = sqlite3.connect(settings.db_path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


@contextmanager
def get_db():
    """Connection context manager — commits on success, rolls back on error."""
    con = _connect()
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db() -> None:
    """Create tables if they don't exist. Idempotent; called on app startup."""
    with get_db() as con:
        con.executescript(SCHEMA)


# --- users ------------------------------------------------------------
def upsert_user(con: sqlite3.Connection, garmin_user_id: str, display_name: str | None) -> dict:
    """Insert or fetch the user for a Garmin account; returns the user row as a dict."""
    con.execute(
        "INSERT INTO users (garmin_user_id, display_name, created_at) VALUES (?, ?, ?) "
        "ON CONFLICT(garmin_user_id) DO UPDATE SET display_name=excluded.display_name",
        (garmin_user_id, display_name, now_iso()),
    )
    row = con.execute(
        "SELECT * FROM users WHERE garmin_user_id = ?", (garmin_user_id,)
    ).fetchone()
    return dict(row)


def get_user(con: sqlite3.Connection, user_id: int) -> dict | None:
    row = con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def delete_user(con: sqlite3.Connection, user_id: int) -> None:
    """Hard-delete the user and all their data (tokens + scored runs)."""
    # Explicit deletes (don't rely on cascade) so this is correct regardless of pragma.
    con.execute("DELETE FROM scored_runs WHERE user_id = ?", (user_id,))
    con.execute("DELETE FROM garmin_tokens WHERE user_id = ?", (user_id,))
    con.execute("DELETE FROM users WHERE id = ?", (user_id,))


# --- tokens -----------------------------------------------------------
def save_tokens(con: sqlite3.Connection, user_id: int, access: str, refresh: str,
                expires_at: str, scope: str | None) -> None:
    con.execute(
        "INSERT INTO garmin_tokens (user_id, access_token, refresh_token, expires_at, scope, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET access_token=excluded.access_token, "
        "refresh_token=excluded.refresh_token, expires_at=excluded.expires_at, "
        "scope=excluded.scope, updated_at=excluded.updated_at",
        (user_id, encrypt(access), encrypt(refresh), expires_at, scope, now_iso()),
    )


def get_tokens(con: sqlite3.Connection, user_id: int) -> dict | None:
    row = con.execute("SELECT * FROM garmin_tokens WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["access_token"] = decrypt(d["access_token"])
    d["refresh_token"] = decrypt(d["refresh_token"])
    return d


# --- scored runs cache ------------------------------------------------
def replace_scored_runs(con: sqlite3.Connection, user_id: int, payloads: list[dict]) -> None:
    """Replace the user's cached runs with a freshly scored batch."""
    import json
    con.execute("DELETE FROM scored_runs WHERE user_id = ?", (user_id,))
    con.executemany(
        "INSERT INTO scored_runs (user_id, activity_id, date, payload_json, scored_at) "
        "VALUES (?, ?, ?, ?, ?)",
        [(user_id, p["activity_id"], p.get("date"), json.dumps(p), now_iso()) for p in payloads],
    )


def get_scored_runs(con: sqlite3.Connection, user_id: int) -> list[dict]:
    import json
    rows = con.execute(
        "SELECT payload_json FROM scored_runs WHERE user_id = ? ORDER BY date DESC", (user_id,)
    ).fetchall()
    return [json.loads(r["payload_json"]) for r in rows]


def get_scored_run(con: sqlite3.Connection, user_id: int, activity_id: int) -> dict | None:
    import json
    row = con.execute(
        "SELECT payload_json FROM scored_runs WHERE user_id = ? AND activity_id = ?",
        (user_id, activity_id),
    ).fetchone()
    return json.loads(row["payload_json"]) if row else None
