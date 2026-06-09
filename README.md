# A.T. Field: Weather Defiance Index

A running-analytics app that answers a question your watch won't: how much of
your run was you, and how much was the weather?

It normalizes pace against environmental stress (heat, cold, humidity, wind) to
score an athlete's "A.T. Field Resonance", their ability to hold pace while the
elements try to break them. It then classifies each session and shows it in a
NERV-issue tactical dashboard (yes, it's an *Evangelion* theme).

<p align="center">
  <img src="docs/screenshots/dashboard.png" width="80%" alt="Weather Defiance Index dashboard">
</p>
<p align="center">
  <img src="docs/screenshots/login.png" width="48%" alt="Garmin login gate">
</p>

## What it does

- **Weather-adjusts every run.** A physiologically-motivated model computes a
  Weather Penalty Factor (min/km) from temperature, a humidity heat-index
  interaction, and quadratic wind drag, then credits it back to reveal your
  weather-neutralized pace.
- **Scores 0 to 100.** A logistic Resonance Score compares that neutralized pace
  to your personal perfect-day baseline, which is auto-derived from your own history.
- **Classifies the session.** A hybrid SPEED / BASE / RECOVERY classifier learns
  your HR-max and pace distribution, clusters runs with KMeans, then refines with
  physiological guardrails. It explains every call.
- **Logs you in with Garmin.** OAuth 2.0 PKCE, so you authorize on Garmin's own
  page and the app never sees your password.

## Architecture

```
Garmin (OAuth 2.0 PKCE)
        |  authorize, token, Activity API
        v
FastAPI backend  --reuses-->  scoring engine (pure, data-source agnostic)
  /api/auth/* /me /runs /sync
        |
        |-- RunProvider seam:  MockProvider <-> GarminProvider   (a config flip)
        |-- Weather seam:      Open-Meteo archive <-> cached
        |-- SQLite:            users, garmin_tokens (encrypted), scored_runs
        ^
        |  fetch (signed cookie session)
React + Vite:  App.jsx auth gate -> Login -> <ATFieldDashboard runs={...} />
```

A few decisions worth calling out:

- **One scoring contract, two callers.** The per-run payload is produced by a
  single `score_runs_df()` shared by both the CLI exporter and the API, so the
  dashboard's data shape can't drift between them.
- **A provider seam** (`RunProvider` ABC) let me build and test the whole stack
  (auth, DB, scoring, frontend) against mock data before external Garmin access
  was granted. Going live is a config switch, not a rewrite.
- **Security basics:** OAuth tokens are Fernet-encrypted at rest, "disconnect"
  hard-deletes a user's tokens and runs, and sessions are signed HTTP-only cookies.

## Tech stack

**Backend:** Python, FastAPI, pandas / NumPy, scikit-learn (KMeans), SQLite,
httpx, cryptography (Fernet), OAuth 2.0 PKCE.
**Frontend:** React 18, Vite, Tailwind CSS, lucide-react.
**Data:** Garmin Activity API, Open-Meteo historical weather.

## Quickstart

The repo ships with a synthetic dataset, so it runs without any Garmin setup.

```bash
# 1. Backend (mock mode, uses the bundled sample runs)
cd backend
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000

# 2. Frontend (in another terminal)
cd web
npm install
npm run dev          # http://localhost:5173
```

Open http://localhost:5173, click AUTHENTICATE WITH GARMIN (mock login in dev),
and the dashboard loads the sample runs scored end to end.

## How the engine works (the interesting part)

| Component | File | Idea |
|---|---|---|
| Weather Penalty Factor | `backend/at_field_engine.py` | Quadratic temp penalty outside a comfort band. Humidity only bites when warm (heat-index). Wind modeled as `v + v^2` headwind drag. Components sum to an auditable total. |
| Resonance Score | `backend/at_field_engine.py` | `100 / (1 + e^{k(d - c)})` where `d = adjusted_pace - baseline`. Smooth, no cliff edges. |
| Session classifier | `backend/session_classifier.py` | Learns the athlete, runs KMeans(k=3) over standardized features, applies physiological guardrails, and writes a human-readable rationale. Degrades gracefully without sklearn. |
| Scoring contract | `backend/scoring_core.py` | Single `score_runs_df()` shared by the CLI and the API. |

## Project status

Built and verified end to end in mock mode. The real Garmin integration
(`GarminProvider` plus live PKCE token exchange) is written and import-checked
but awaiting Garmin Connect Developer Program approval before live testing. At
that point it's a `DATA_PROVIDER=garmin` config flip plus credentials.

## License

[MIT](LICENSE)
