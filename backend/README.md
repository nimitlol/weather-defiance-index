# A.T. Field — Weather Defiance Index :: backend engine

Data-science core for scoring an athlete's **A.T. Field Resonance** — their
ability to hold running pace while heat, cold, humidity, and wind try to break them.

## Files
| File | What it does |
|------|--------------|
| `at_field_engine.py` | Pure-function engine: WPF, weather-adjusted pace, resonance score, Berserk/Signal-Lost detector, mock-run generator, `summarize_run()` → JSON. No I/O. |
| `garmin_adapter.py` | Bridges Nimit's real Garmin runs (fitness-coach `garmin.db` + cached weather) into the engine; estimates the perfect-day baseline. |
| `requirements.txt` | pandas, numpy, scikit-learn (optional), scipy. |

## The pipeline
1. **Weather Penalty Factor (WPF)** — `compute_wpf(temp_c, humidity, wind_kmh)` →
   per-stressor penalty in min/km vs the 10°C / 0% / 0 km/h baseline. Temp is
   quadratic outside a 5–15°C comfort band; humidity feeds a heat-index "feels-like"
   that only bites when warm; wind is a mild quadratic (drag ~ v²).
2. **Weather-Adjusted Pace** = `Actual_Pace − WPF` (credits effort in bad weather).
3. **Resonance Score (0–100)** — logistic on `adjusted_pace − baseline_pace`.
   Calibrated so beating baseline ≈ 100, +1.0 min/km worse ≈ 40 (Field Collapse).
4. **Berserk / Signal-Lost detector** — anaerobic-zone gate (anchored to the
   athlete's HRmax) × speed decoupling. BERSERK = anaerobic & holding/surging;
   SIGNAL_LOST = anaerobic & pace collapsing. Optional IsolationForest pass.
5. **`summarize_run(df, baseline_pace)`** → the output contract:
   `avg_actual_pace, avg_weather_adjusted_pace, weather_penalty_factor,
   at_field_resonance_score, status_code` (+ wpf breakdown, conditions, anomalies).

## Run it
```powershell
cd "C:\Users\nimit\Documents\at field\backend"
python at_field_engine.py      # mock scenarios: clean / berserk / signal_lost / brutal_heat
python garmin_adapter.py        # scores your real recent Garmin runs
```

## Streamlit / API usage
```python
from at_field_engine import summarize_run, generate_mock_run, EngineConfig
df = generate_mock_run(scenario="brutal_heat")
result = summarize_run(df, baseline_pace=6.45, hr_max=190)   # -> dict, ready to json.dumps
```
All constants live in `EngineConfig` (frozen dataclass) — tune without touching logic.

## Real-data status
Run summaries (pace + HR) come from the fitness-coach SQLite DB; per-run **weather**
is fetched separately via Garmin's `get_activity_weather` (the six most-recent runs
are cached in `garmin_adapter.REAL_RUNS`, so this works offline). Per-second
HR/pace for live Berserk/Signal-Lost detection comes from `get_activity_details`
— wire that into `summarize_run()` for full anomaly scoring on real runs.
