"""
Session-type classifier — SPEED / BASE / RECOVERY (+ LONG)
=========================================================

Figures out what *kind* of run each session was, the way a coach would: from
intensity (HR vs the athlete's own max), pace relative to the athlete's norm,
and Garmin's anaerobic Training Effect (a direct fingerprint of speed work).

It's a hybrid "understanding" model, not a fixed rule sheet:
  1. It LEARNS the individual — robust HR-max, pace distribution — from history,
     so thresholds adapt to the athlete instead of being hardcoded.
  2. It DISCOVERS the natural groupings with KMeans (k=3) over standardized
     features, then labels clusters by their intensity ordering.
  3. It REFINES with physiological guardrails (clear anaerobic work = speed;
     very easy = recovery; very long = base/long), and explains every call.

Falls back to the rule layer alone if scikit-learn isn't installed.

Inputs per run: pace_min_km, avg_hr, max_hr, distance_km, duration_min,
                aerobic_te, anaerobic_te.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

try:
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler
    _HAVE_SKLEARN = True
except Exception:  # pragma: no cover
    _HAVE_SKLEARN = False


@dataclass
class ClassifierConfig:
    # personalised intensity bands (fraction of athlete HR-max)
    recovery_hr_frac: float = 0.74     # below this & easy pace -> recovery
    speed_hr_frac: float = 0.90        # at/above this -> speed regardless
    speed_anaerobic_te: float = 1.5    # anaerobic TE at/above this -> speed
    long_run_km: float = 15.0          # at/above this -> base (long run)
    hr_max_percentile: float = 96.0    # robust athlete HR-max from per-run maxima
    random_state: int = 0


@dataclass
class SessionClassifier:
    cfg: ClassifierConfig = field(default_factory=ClassifierConfig)
    hr_max_: float = 0.0
    pace_median_: float = 0.0
    pace_std_: float = 1.0
    _km: Optional[object] = None
    _scaler: Optional[object] = None
    _cluster_to_label: Optional[dict] = None

    # --------------------------------------------------------------
    FEATURES = ("hr_frac", "rel_pace", "anaerobic_te")

    def _features(self, df: pd.DataFrame) -> pd.DataFrame:
        f = pd.DataFrame(index=df.index)
        f["hr_frac"] = df["avg_hr"] / self.hr_max_
        # rel_pace > 0 means faster than the athlete's typical run
        f["rel_pace"] = (self.pace_median_ - df["pace_min_km"]) / self.pace_std_
        f["anaerobic_te"] = df["anaerobic_te"].fillna(0.0)
        return f

    def fit(self, df: pd.DataFrame) -> "SessionClassifier":
        """Learn the athlete's profile and (if available) the cluster geometry."""
        self.hr_max_ = float(np.nanpercentile(df["max_hr"], self.cfg.hr_max_percentile))
        self.pace_median_ = float(df["pace_min_km"].median())
        self.pace_std_ = float(df["pace_min_km"].std(ddof=0)) or 1.0

        if _HAVE_SKLEARN and len(df) >= 6:
            X = self._features(df)[list(self.FEATURES)].to_numpy()
            self._scaler = StandardScaler().fit(X)
            Xs = self._scaler.transform(X)
            self._km = KMeans(n_clusters=3, n_init=10, random_state=self.cfg.random_state).fit(Xs)
            # order clusters by an intensity composite of their centroids
            centroids = self._km.cluster_centers_  # already standardized space
            intensity = centroids.sum(axis=1)      # hr_frac + rel_pace + anaerobic_te
            order = np.argsort(intensity)          # low -> high
            self._cluster_to_label = {
                int(order[0]): "RECOVERY", int(order[1]): "BASE", int(order[2]): "SPEED"
            }
        return self

    # --------------------------------------------------------------
    def _rule_label(self, hr_frac, rel_pace, anaerobic_te, distance_km):
        """Physiological guardrails, applied over the cluster guess.

        Order matters: real anaerobic work is speed even in a long run; otherwise
        a long run is base (its high avg HR is cardiac drift, not quality work);
        only then does a high steady HR read as a threshold/speed effort.
        """
        if anaerobic_te >= self.cfg.speed_anaerobic_te:
            return "SPEED", "override"
        if distance_km >= self.cfg.long_run_km:
            return "BASE", "long"
        if hr_frac >= self.cfg.speed_hr_frac:
            return "SPEED", "override"
        if hr_frac < self.cfg.recovery_hr_frac and rel_pace <= 0:
            return "RECOVERY", "easy"
        return None, None

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return df with session_type, intensity_index (0-100), confidence, rationale."""
        if self.hr_max_ == 0.0:
            self.fit(df)
        feats = self._features(df)

        # cluster guess
        if self._km is not None:
            Xs = self._scaler.transform(feats[list(self.FEATURES)].to_numpy())
            clusters = self._km.predict(Xs)
            cluster_labels = [self._cluster_to_label[int(c)] for c in clusters]
        else:
            cluster_labels = [None] * len(df)

        out_rows = []
        for (idx, row), fr, cl in zip(df.iterrows(), feats.itertuples(index=False), cluster_labels):
            hr_frac, rel_pace, an_te = fr.hr_frac, fr.rel_pace, fr.anaerobic_te
            dist = float(row.get("distance_km", row.get("distance_m", 0) / 1000 if "distance_m" in row else 0))

            rule, why = self._rule_label(hr_frac, rel_pace, an_te, dist)
            label = rule or cl or self._fallback(hr_frac, rel_pace)
            source = "rule" if rule else ("cluster" if cl else "fallback")

            intensity = self._intensity_index(hr_frac, rel_pace, an_te)
            out_rows.append({
                "session_type": label,
                "intensity_index": round(intensity, 0),
                "session_confidence": self._confidence(label, source, hr_frac, an_te, why),
                "session_rationale": self._rationale(label, why, hr_frac, an_te, dist, rel_pace),
                "hr_frac": round(hr_frac, 3),
            })
        return pd.DataFrame(out_rows, index=df.index)

    # --------------------------------------------------------------
    @staticmethod
    def _fallback(hr_frac, rel_pace):
        if hr_frac >= 0.85:
            return "SPEED"
        if hr_frac < 0.74 and rel_pace <= 0:
            return "RECOVERY"
        return "BASE"

    def _intensity_index(self, hr_frac, rel_pace, an_te):
        """0-100 effort score: HR is the spine, anaerobic TE & fast pace add on top."""
        base = (hr_frac - 0.6) / (0.98 - 0.6)            # 60%..98% max HR -> 0..1
        val = 0.7 * base + 0.18 * np.clip(an_te / 4.0, 0, 1) + 0.12 * np.clip(rel_pace / 2.0, -1, 1)
        return float(np.clip(val, 0, 1) * 100)

    @staticmethod
    def _confidence(label, source, hr_frac, an_te, why):
        if source == "rule" and (an_te >= 1.5 or hr_frac >= 0.90 or hr_frac < 0.70):
            return "high"
        if source == "cluster":
            return "medium"
        return "medium" if source == "rule" else "low"

    def _rationale(self, label, why, hr_frac, an_te, dist, rel_pace):
        hr_pct = f"{hr_frac * 100:.0f}% max HR"
        if why == "override" and an_te >= self.cfg.speed_anaerobic_te:
            return f"Anaerobic Training Effect {an_te:.1f} + {hr_pct} — clear quality/speed work."
        if why == "override":
            return f"{hr_pct} sits in the threshold zone — speed/quality effort."
        if why == "long":
            return f"{dist:.0f} km long run at {hr_pct} — aerobic base."
        if why == "easy":
            return f"{hr_pct}, pace easier than your norm — recovery run."
        if label == "SPEED":
            return f"{hr_pct}, faster than your typical pace — speed/tempo."
        if label == "RECOVERY":
            return f"{hr_pct}, relaxed pace — recovery."
        return f"{hr_pct}, steady aerobic effort — base/easy run."


def classify_runs(df: pd.DataFrame, cfg: ClassifierConfig = ClassifierConfig()) -> pd.DataFrame:
    """Convenience: fit + classify in one call. df needs pace_min_km, avg_hr,
    max_hr, distance_km, anaerobic_te (aerobic_te optional)."""
    clf = SessionClassifier(cfg).fit(df)
    return df.join(clf.classify(df))


if __name__ == "__main__":
    import sqlite3
    from pathlib import Path
    DB = Path(r"C:\Users\nimit\Documents\fitness-coach\data\garmin.db")
    con = sqlite3.connect(str(DB))
    df = pd.read_sql(
        "SELECT activity_id,start_time,distance_m,avg_speed_mps,avg_hr,max_hr,anaerobic_te,aerobic_te "
        "FROM activities WHERE activity_type LIKE '%run%' ORDER BY start_time DESC", con)
    con.close()
    df["pace_min_km"] = 1000 / df["avg_speed_mps"] / 60
    df["distance_km"] = df["distance_m"] / 1000

    res = classify_runs(df)
    counts = res["session_type"].value_counts().to_dict()
    print("learned HR-max:", round(SessionClassifier().fit(df).hr_max_, 0), "| counts:", counts, "\n")
    for _, r in res.iterrows():
        print(f"{r['start_time'][:10]}  {r['distance_km']:5.1f}km  {r['pace_min_km']:.2f}/km  "
              f"HR{r['avg_hr']:.0f}  anaTE{r['anaerobic_te']:.1f}  ->  "
              f"{r['session_type']:<8} (int {r['intensity_index']:.0f}, {r['session_confidence']})  {r['session_rationale']}")
