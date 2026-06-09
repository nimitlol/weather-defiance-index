"""Fetch per-run weather for every run in the fitness-coach garmin.db and cache
it to weather_cache.json, so the engine can score the full history offline.

Garmin keeps weather on a separate endpoint (not in the activities table), so we
hit get_activity_weather once per run, reusing the cached OAuth tokens that
snapshot.py already established (~/.garminconnect). Idempotent: re-running only
fetches runs missing from the cache (use --refresh to refetch all).

    python build_weather_cache.py
    python build_weather_cache.py --refresh
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FITNESS_COACH = Path(r"C:\Users\nimit\Documents\fitness-coach")
DB = FITNESS_COACH / "data" / "garmin.db"
CACHE = HERE / "weather_cache.json"
TOKENSTORE = os.environ.get("GARMINTOKENS", str(Path.home() / ".garminconnect"))


def load_env(path: Path) -> None:
    """Minimal .env loader (avoids a python-dotenv dependency)."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def init_api():
    """Log in, reusing cached tokens (same pattern as snapshot.py)."""
    from garminconnect import Garmin
    try:
        api = Garmin()
        api.login(TOKENSTORE)
        return api
    except Exception:
        pass
    email = os.environ.get("GARMIN_EMAIL")
    password = os.environ.get("GARMIN_PASSWORD")
    if not email or not password:
        sys.exit("No cached token and GARMIN_EMAIL/PASSWORD not set in fitness-coach/.env")
    api = Garmin(email=email, password=password, return_on_mfa=True)
    r1, r2 = api.login(TOKENSTORE)
    if r1 == "needs_mfa":
        code = input("Garmin MFA code: ").strip()
        api.resume_login(r2, code)
        api.login(TOKENSTORE)
    return api


def run_ids(con) -> list[int]:
    rows = con.execute(
        "SELECT activity_id FROM activities WHERE activity_type LIKE '%run%' ORDER BY start_time DESC"
    ).fetchall()
    return [int(r[0]) for r in rows]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="refetch all (ignore cache)")
    args = ap.parse_args()

    load_env(FITNESS_COACH / ".env")
    cache = {} if args.refresh else (json.loads(CACHE.read_text()) if CACHE.exists() else {})

    con = sqlite3.connect(str(DB))
    ids = run_ids(con)
    con.close()

    todo = [a for a in ids if str(a) not in cache]
    print(f"{len(ids)} runs total · {len(cache)} cached · {len(todo)} to fetch")
    if not todo:
        print("cache already complete.")
        return 0

    api = init_api()
    fetched = 0
    for aid in todo:
        try:
            w = api.get_activity_weather(aid) or {}
            if w and w.get("temp") is not None:
                cache[str(aid)] = {
                    "temp_f": w.get("temp"),
                    "apparent_f": w.get("apparentTemp"),
                    "humidity_pct": w.get("relativeHumidity"),
                    "wind_mph": w.get("windSpeed"),
                    "wind_gust_mph": w.get("windGust"),
                    "wind_dir": w.get("windDirectionCompassPoint"),
                    "condition": (w.get("weatherTypeDTO") or {}).get("desc"),
                }
                print(f"  {aid}  {cache[str(aid)]['temp_f']}F  {cache[str(aid)]['condition']}")
            else:
                cache[str(aid)] = None  # indoor / no weather; cache the miss
                print(f"  {aid}  (no weather — indoor?)")
            fetched += 1
        except Exception as e:  # keep going; unofficial API is flaky
            print(f"  {aid}  ERROR: {e}")
        time.sleep(0.4)  # be gentle on the unofficial endpoint
        if fetched % 10 == 0:
            CACHE.write_text(json.dumps(cache, indent=2))  # checkpoint

    CACHE.write_text(json.dumps(cache, indent=2))
    have = sum(1 for v in cache.values() if v)
    print(f"done. weather for {have}/{len(ids)} runs cached -> {CACHE.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
