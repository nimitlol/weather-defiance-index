# Weather Defiance Index — dashboard (web)

Single-page React dashboard for weather-adjusted running performance. Tactical
NERV-style look (pure-black, razor 1px panels, orange, red alerts) but every label
says what it actually measures.

## Run
```powershell
cd "C:\Users\nimit\Documents\at field\web"
npm install
npm run dev        # http://localhost:5173  (also exposed on LAN for phone)
```

## Stack
React 18 · Vite · Tailwind CSS v3 · lucide-react. The dashboard lives in one
self-contained component: `src/ATFieldDashboard.jsx` (keyframes injected inline,
palette via Tailwind arbitrary values — drop it into any React app as-is).
`src/sampleRuns.js` holds six real Garmin runs scored by the backend engine.

## Data
`sampleRuns.js` is auto-generated from **all** Garmin runs (43) by
`backend/garmin_adapter.py --emit`: each run is weather-scored and tagged with a
session type (SPEED / BASE / RECOVERY) by `backend/session_classifier.py`.
Refresh: `python build_weather_cache.py` then `python garmin_adapter.py --emit`.

## Interactive
- **Session classifier panel** — shows the selected run's type, a 0–100 intensity
  meter, model confidence, and a plain-English rationale.
- **Run selector + filter** — filter by ALL / SPEED / BASE / RECOVERY; each chip
  shows date, distance, session tag, and defiance score; the dashboard updates.
- **Run selector** — switch between scored runs; the whole dashboard updates.
- **Baseline-pace slider** — drag your perfect-day reference pace; the Weather
  Defiance Score, gauge, status, and log recompute live (the engine's resonance
  logistic is ported to JS in the component). Reset button restores the engine's
  estimated baseline.
- **Expandable weather cards** — click a card to reveal that stressor's exact
  pace penalty (from `wpf_breakdown`).
- **Log** pauses on hover.

## Wiring to the backend engine
`<ATFieldDashboard runs={[payload, ...]} />` consumes the engine JSON **verbatim**:
`avg_actual_pace`, `avg_weather_adjusted_pace` (decimal min/km → rendered m:ss),
`weather_penalty_factor`, `at_field_resonance_score` (0–100 → "Weather Defiance
Score"), `status_code`, `conditions.{temp_c,humidity_pct,wind_kmh}`,
`wpf_breakdown`, `heart_rate`, `max_hr`, `baseline_pace`.

`status_code` → plain UI label:

| engine `status_code` | UI label | colour |
|----------------------|----------|--------|
| `STANDARD_OPERATIONS` | ON TARGET | lime |
| `MAXIMUM_OUTPUT` | OUTPERFORMING | orange |
| `FIELD_COLLAPSE` | UNDERPERFORMING | flashing red + fractured hexes |
| `CODE_BERSERK` | ANAEROBIC REDLINE | flashing red + heartbeat HR |

`heart_rate` / `max_hr` are now emitted by `garmin_adapter.score_real_run()`.

## Modules
Header (title + live clock + status badge) · run selector · central SVG hexagonal
score visualizer (honeycomb + octagon frame + gauge ring; glows orange, fractures
red below 40%) · left weather-condition cards · baseline slider · right
pace + heart-rate monitor · bottom activity-log ticker (constant LIVE indicator).
