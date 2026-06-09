/**
 * WEATHER DEFIANCE INDEX :: Running Performance Dashboard
 * =======================================================
 * Single-file, responsive React dashboard. Tactical NERV-style look, but every
 * label says what it actually measures. Consumes the backend engine JSON:
 *
 *   {
 *     avg_actual_pace, avg_weather_adjusted_pace, weather_penalty_factor,  // min/km
 *     at_field_resonance_score,   // 0..100  -> "Weather Defiance Score"
 *     status_code: "MAXIMUM_OUTPUT" | "STANDARD_OPERATIONS" | "FIELD_COLLAPSE" | "CODE_BERSERK",
 *     conditions: { temp_c, humidity_pct, wind_kmh },
 *     wpf_breakdown: { total, temperature, humidity, wind, feels_like_c },
 *     heart_rate, max_hr, baseline_pace,
 *   }
 *
 * Interactive: switch between runs, drag the baseline-pace slider to recompute
 * the score live, and expand each weather card to see its pace penalty.
 */
import React, { useEffect, useMemo, useState } from "react";
import {
  Activity, Thermometer, Wind, Droplets, Gauge, HeartPulse, Zap,
  AlertTriangle, Radio, RotateCcw, ChevronDown,
} from "lucide-react";
import { RUNS } from "./sampleRuns.js";
import { C, KEYFRAMES } from "./theme.js";

/* --------- engine resonance formula, ported for the live slider --------- */
const RES_K = 2.6, RES_CENTER = 0.85;
function resonanceScore(adjustedPace, baselinePace) {
  const d = adjustedPace - baselinePace;
  return Math.max(0, Math.min(100, 100 / (1 + Math.exp(RES_K * (d - RES_CENTER)))));
}
function classifyStatus(score) {
  if (score >= 85) return "MAXIMUM_OUTPUT";
  if (score < 40) return "FIELD_COLLAPSE";
  return "STANDARD_OPERATIONS";
}

/* ------------------------- status presentation ------------------------- */
function statusMeta(code) {
  switch (code) {
    case "STANDARD_OPERATIONS": return { label: "ON TARGET", short: "ON TARGET", color: C.green, blink: false, critical: false };
    case "MAXIMUM_OUTPUT":      return { label: "OUTPERFORMING", short: "OUTPERF.", color: C.orange, blink: false, critical: false };
    case "CODE_BERSERK":        return { label: "ANAEROBIC REDLINE", short: "REDLINE", color: C.red, blink: true, critical: true, berserk: true };
    case "FIELD_COLLAPSE":      return { label: "UNDERPERFORMING", short: "UNDERPERF.", color: C.red, blink: true, critical: true };
    default:                    return { label: String(code || "—"), short: "—", color: C.muted, blink: false, critical: false };
  }
}

/* session type -> presentation (ascending intensity: recovery→base→speed) */
function sessionMeta(type) {
  switch (type) {
    case "SPEED":    return { label: "SPEED", color: C.red, blurb: "QUALITY / INTERVALS" };
    case "RECOVERY": return { label: "RECOVERY", color: C.green, blurb: "EASY / RESTORATIVE" };
    case "BASE":     return { label: "BASE", color: C.orange, blurb: "AEROBIC / STEADY" };
    default:         return { label: type || "—", color: C.muted, blurb: "" };
  }
}

/* ----------------------------- helpers ----------------------------- */
function formatPace(min) {
  if (min == null || !isFinite(min)) return "--:--";
  let m = Math.floor(min), s = Math.round((min - m) * 60);
  if (s === 60) { s = 0; m += 1; }
  return `${m}:${String(s).padStart(2, "0")}`;
}
const pad2 = (n) => String(n).padStart(2, "0");
function useClock() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => { const id = setInterval(() => setNow(new Date()), 1000); return () => clearInterval(id); }, []);
  return now;
}

/* ----------------------------- primitives ----------------------------- */
function Panel({ children, className = "", borderColor = C.orange, style }) {
  return <div className={`relative bg-[#0A0A0C] ${className}`} style={{ border: `1px solid ${borderColor}`, ...style }}>{children}</div>;
}
function BracketLabel({ children, color = C.muted }) {
  return <span className="absolute top-2 left-2 text-[10px] font-black uppercase tracking-[0.2em] z-10" style={{ color }}>[{children}]</span>;
}
function CornerTicks({ color = C.orange }) {
  const t = "absolute w-2 h-2", s = { borderColor: color };
  return (<>
    <span className={`${t} top-0 left-0 border-t border-l`} style={s} />
    <span className={`${t} top-0 right-0 border-t border-r`} style={s} />
    <span className={`${t} bottom-0 left-0 border-b border-l`} style={s} />
    <span className={`${t} bottom-0 right-0 border-b border-r`} style={s} />
  </>);
}
function SectionHeader({ icon: Icon, children }) {
  return (
    <div className="flex items-center gap-2 px-1">
      <Icon size={13} color={C.orange} />
      <span className="text-[10px] font-black uppercase tracking-[0.25em]" style={{ color: C.orange }}>{children}</span>
      <span className="flex-1 h-px ml-1" style={{ background: `${C.orange}33` }} />
    </div>
  );
}

/* ============================== HEADER ============================== */
function TacticalHeader({ status }) {
  const now = useClock();
  return (
    <Panel className="px-3 sm:px-5 py-2.5 flex items-center justify-between gap-3 flex-wrap">
      <div className="flex items-center gap-3 min-w-0">
        <Radio size={18} color={C.orange} className="wdi-glow shrink-0" />
        <div className="leading-none min-w-0">
          <div className="text-xs sm:text-sm font-black uppercase tracking-[0.25em] truncate" style={{ color: C.orange }}>
            WEATHER DEFIANCE INDEX
          </div>
          <div className="text-[9px] font-bold uppercase tracking-[0.3em] mt-1" style={{ color: C.muted }}>
            WEATHER-ADJUSTED RUNNING PERFORMANCE
          </div>
        </div>
      </div>
      <div className="flex items-center gap-3 sm:gap-5">
        <div className="font-mono font-black text-lg sm:text-2xl tracking-widest tabular-nums" style={{ color: C.ink }}>
          {pad2(now.getHours())}<span className="wdi-clock-sep" style={{ color: C.orange }}>:</span>
          {pad2(now.getMinutes())}<span className="wdi-clock-sep" style={{ color: C.orange }}>:</span>
          {pad2(now.getSeconds())}
        </div>
        <StatusBadge status={status} />
      </div>
    </Panel>
  );
}
function StatusBadge({ status }) {
  const m = statusMeta(status);
  return (
    <div className={`flex items-center gap-2 px-3 py-1.5 ${m.blink ? "wdi-flashred" : ""}`} style={{ border: `1px solid ${m.color}`, background: `${m.color}14` }}>
      <span className="w-2 h-2" style={{ background: m.color, boxShadow: `0 0 8px ${m.color}` }} />
      <span className="text-[10px] sm:text-xs font-black uppercase tracking-[0.18em]" style={{ color: m.color }}>{m.label}</span>
    </div>
  );
}

/* ========================= RUN SELECTOR (interactive + filter) ========================= */
const FILTERS = ["ALL", "SPEED", "BASE", "RECOVERY"];
function RunSelector({ runs, selectedId, onSelect, filter, onFilter }) {
  const shown = filter === "ALL" ? runs : runs.filter((r) => r.session_type === filter);
  return (
    <Panel className="px-3 pt-7 pb-3">
      <BracketLabel>SELECT RUN — {shown.length} OF {runs.length} SESSIONS</BracketLabel>
      <div className="absolute top-1.5 right-2 flex gap-1">
        {FILTERS.map((f) => {
          const active = filter === f;
          const c = f === "ALL" ? C.ink : sessionMeta(f).color;
          return (
            <button key={f} onClick={() => onFilter(f)}
              className="px-2 py-1 text-[9px] font-black uppercase tracking-wider transition-colors"
              style={{ border: `1px solid ${active ? c : "#1c1c22"}`, color: active ? c : C.muted, background: active ? `${c}14` : "transparent" }}>
              {f}
            </button>
          );
        })}
      </div>
      <div className="flex gap-2 overflow-x-auto pb-1 mt-1">
        {shown.map((r) => {
          const sm = sessionMeta(r.session_type);
          const active = r.activity_id === selectedId;
          return (
            <button key={r.activity_id} onClick={() => onSelect(r.activity_id)}
              className="shrink-0 text-left px-3 py-2 transition-all duration-150 min-w-[132px]"
              style={{ border: `1px solid ${active ? sm.color : "#1c1c22"}`, background: active ? `${sm.color}1a` : "transparent", boxShadow: active ? `0 0 10px ${sm.color}55` : "none" }}>
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-black tabular-nums" style={{ color: active ? C.ink : C.muted }}>{r.date}</span>
                <span className="text-[8px] font-black uppercase tracking-wider px-1" style={{ color: sm.color, border: `1px solid ${sm.color}66` }}>{sm.label}</span>
              </div>
              <div className="text-[9px] font-bold uppercase tracking-wider truncate" style={{ color: C.muted }}>{r.distance_km}KM · {r.condition}</div>
              <div className="mt-1 flex items-center gap-1.5">
                <span className="w-1.5 h-1.5" style={{ background: statusMeta(r.status_code).color }} />
                <span className="text-[10px] font-black tabular-nums" style={{ color: statusMeta(r.status_code).color }}>{r.at_field_resonance_score.toFixed(0)}% DEFIANCE</span>
              </div>
            </button>
          );
        })}
      </div>
    </Panel>
  );
}

/* ===================== SESSION CLASSIFICATION (model output) ===================== */
function SessionPanel({ run }) {
  const sm = sessionMeta(run.session_type);
  const intensity = run.intensity_index ?? 0;
  return (
    <Panel className="px-4 pt-7 pb-3" borderColor={sm.color}>
      <BracketLabel color={sm.color}>SESSION CLASSIFIER — {run.session_confidence?.toUpperCase()} CONFIDENCE</BracketLabel>
      <div className="flex flex-col sm:flex-row sm:items-center gap-3 sm:gap-5">
        <div className="flex items-center gap-3 shrink-0">
          <Activity size={22} color={sm.color} />
          <div className="leading-none">
            <div className="text-2xl font-black uppercase tracking-wider" style={{ color: sm.color }}>{sm.label}</div>
            <div className="text-[9px] font-bold uppercase tracking-[0.2em] mt-1" style={{ color: C.muted }}>{sm.blurb} · {run.distance_km}KM · {Math.round(run.duration_min)}MIN</div>
          </div>
        </div>
        {/* intensity meter */}
        <div className="flex-1 min-w-[140px]">
          <div className="flex justify-between text-[9px] font-black uppercase tracking-wider mb-1">
            <span style={{ color: C.muted }}>INTENSITY INDEX</span>
            <span className="tabular-nums" style={{ color: sm.color }}>{intensity}/100</span>
          </div>
          <div className="h-2 w-full" style={{ background: "#1c1c22" }}>
            <div className="h-full transition-all duration-300" style={{ width: `${intensity}%`, background: sm.color, boxShadow: `0 0 8px ${sm.color}` }} />
          </div>
          <div className="mt-2 text-[10px] font-bold leading-snug" style={{ color: C.ink }}>{run.session_rationale}</div>
        </div>
      </div>
    </Panel>
  );
}

/* ====================== CENTRAL VISUALIZER (SVG) ====================== */
const VB = 420, CENTER = VB / 2;
function hexPoints(cx, cy, size) {
  return Array.from({ length: 6 }, (_, i) => {
    const a = (Math.PI / 180) * (60 * i - 30);
    return `${(cx + size * Math.cos(a)).toFixed(1)},${(cy + size * Math.sin(a)).toFixed(1)}`;
  }).join(" ");
}
function honeycomb(R, size) {
  const out = [];
  for (let q = -R; q <= R; q++)
    for (let r = Math.max(-R, -q - R); r <= Math.min(R, -q + R); r++)
      out.push({ x: CENTER + size * Math.sqrt(3) * (q + r / 2), y: CENTER + size * 1.5 * r, ring: Math.max(Math.abs(q), Math.abs(r), Math.abs(q + r)) });
  return out;
}
function Visualizer({ score, status }) {
  const m = statusMeta(status);
  const critical = m.critical || score < 40;
  const stroke = critical ? C.red : C.orange;
  const hexSize = 34;
  const cells = useMemo(() => honeycomb(3, hexSize), []);
  const Rr = 196, circ = 2 * Math.PI * Rr, dash = circ * (1 - Math.max(0, Math.min(100, score)) / 100);

  return (
    <div className="relative w-full max-w-[460px] aspect-square mx-auto select-none">
      <svg viewBox={`0 0 ${VB} ${VB}`} className="w-full h-full">
        <defs>
          <radialGradient id="wdi-core" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor={stroke} stopOpacity="0.18" />
            <stop offset="60%" stopColor={stroke} stopOpacity="0.05" />
            <stop offset="100%" stopColor={stroke} stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle cx={CENTER} cy={CENTER} r={150} fill="url(#wdi-core)" />
        <g className={critical ? "wdi-fracture" : "wdi-glow"}>
          {cells.map((c, i) => (
            <polygon key={i} points={hexPoints(c.x, c.y, hexSize - 2)} fill="none" stroke={stroke}
              strokeWidth={c.ring === 0 ? 2 : 1} style={{ opacity: 0.5 - c.ring * 0.12 }} />
          ))}
        </g>
        {[120, 160].map((r, i) => (
          <polygon key={`o${i}`} fill="none" stroke={stroke} strokeWidth="1" style={{ opacity: 0.3 }}
            points={Array.from({ length: 8 }, (_, k) => {
              const a = (Math.PI / 180) * (45 * k - 22.5);
              return `${(CENTER + r * Math.cos(a)).toFixed(1)},${(CENTER + r * Math.sin(a)).toFixed(1)}`;
            }).join(" ")} />
        ))}
        <circle cx={CENTER} cy={CENTER} r={Rr} fill="none" stroke={`${stroke}22`} strokeWidth="3" />
        <circle cx={CENTER} cy={CENTER} r={Rr} fill="none" stroke={stroke} strokeWidth="3"
          strokeDasharray={circ} strokeDashoffset={dash} transform={`rotate(-90 ${CENTER} ${CENTER})`}
          className={critical ? "wdi-glowred" : "wdi-glow"} style={{ transition: "stroke-dashoffset .5s ease" }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
        <div className="text-[10px] font-black uppercase tracking-[0.3em] mb-1 text-center px-2" style={{ color: C.muted }}>
          WEATHER DEFIANCE SCORE
        </div>
        <div className={`font-black tabular-nums leading-none ${critical ? "wdi-glowred" : "wdi-glow"}`} style={{ color: stroke, fontSize: "clamp(48px,12vw,84px)" }}>
          {score.toFixed(1)}%
        </div>
        <div className="text-[9px] font-bold uppercase tracking-[0.25em] mt-1" style={{ color: C.muted }}>OF BASELINE PACE HELD</div>
        {critical ? (
          <div className="wdi-blink mt-3 flex items-center gap-1.5 text-[11px] font-black uppercase tracking-[0.15em] text-center px-3" style={{ color: C.red }}>
            <AlertTriangle size={13} /> PACE WELL BELOW BASELINE
          </div>
        ) : (
          <div className="mt-3 text-[10px] font-black uppercase tracking-[0.3em]" style={{ color: m.color }}>{m.label}</div>
        )}
      </div>
    </div>
  );
}

/* ===================== LEFT — WEATHER CONDITIONS ===================== */
function EnvCard({ label, icon: Icon, value, unit, subtitle, accent, penalty, penaltyNote }) {
  const [open, setOpen] = useState(false);
  return (
    <Panel className="px-4 pt-7 pb-3 cursor-pointer transition-colors hover:bg-[#0e0e12]" borderColor={accent}>
      <button className="absolute inset-0 w-full h-full z-0" aria-label={`Toggle ${label} detail`} onClick={() => setOpen((o) => !o)} />
      <BracketLabel>{label}</BracketLabel>
      <Icon size={16} color={accent} className="absolute top-2 right-8 opacity-80 pointer-events-none" />
      <ChevronDown size={14} color={C.muted} className="absolute top-2 right-2 transition-transform pointer-events-none" style={{ transform: open ? "rotate(180deg)" : "none" }} />
      <div className="relative pointer-events-none">
        <div className="flex items-baseline gap-1.5">
          <span className="text-3xl font-black tabular-nums" style={{ color: C.ink }}>{value}</span>
          {unit && <span className="text-sm font-bold uppercase" style={{ color: C.muted }}>{unit}</span>}
        </div>
        <div className="mt-1 text-[10px] font-bold uppercase tracking-[0.15em]" style={{ color: accent }}>{subtitle}</div>
        {open && (
          <div className="mt-2 pt-2 flex items-center justify-between" style={{ borderTop: "1px solid #1c1c22" }}>
            <span className="text-[9px] font-bold uppercase tracking-[0.15em]" style={{ color: C.muted }}>{penaltyNote}</span>
            <span className="text-[11px] font-black tabular-nums" style={{ color: penalty > 0.001 ? C.yellow : C.green }}>
              +{penalty.toFixed(3)} min/km
            </span>
          </div>
        )}
      </div>
    </Panel>
  );
}
function WeatherPanel({ conditions, wpf }) {
  const { temp_c, humidity_pct, wind_kmh } = conditions;
  const delta = temp_c - 10;
  const tempAccent = Math.abs(delta) > 12 ? C.red : Math.abs(delta) > 6 ? C.yellow : C.green;
  const windAccent = wind_kmh > 18 ? C.red : wind_kmh > 10 ? C.yellow : C.green;
  const humAccent = humidity_pct > 75 ? C.red : humidity_pct > 60 ? C.yellow : C.green;
  const moisture = humidity_pct > 75 ? "HIGH · SWEAT EVAPORATION POOR" : humidity_pct > 60 ? "MODERATE · COOLING REDUCED" : "LOW · COOLING NORMAL";
  return (
    <div className="flex flex-col gap-3">
      <SectionHeader icon={Thermometer}>WEATHER CONDITIONS</SectionHeader>
      <EnvCard label="TEMPERATURE" icon={Thermometer} value={temp_c.toFixed(1)} unit="°C" accent={tempAccent}
        subtitle={`${delta >= 0 ? "+" : ""}${delta.toFixed(1)}°C VS IDEAL (10°C)`} penalty={wpf.temperature} penaltyNote="ADDED TO PACE BY HEAT/COLD" />
      <EnvCard label="WIND SPEED" icon={Wind} value={wind_kmh.toFixed(1)} unit="KM/H" accent={windAccent}
        subtitle="ESTIMATED HEADWIND IMPACT" penalty={wpf.wind} penaltyNote="ADDED TO PACE BY WIND" />
      <EnvCard label="HUMIDITY" icon={Droplets} value={humidity_pct.toFixed(0)} unit="%" accent={humAccent}
        subtitle={moisture} penalty={wpf.humidity} penaltyNote="ADDED TO PACE BY HUMIDITY" />
    </div>
  );
}

/* ===================== RIGHT — PACE & HEART RATE ===================== */
function PaceCard({ label, value, accent = C.orange, highlight = false, note }) {
  return (
    <Panel className="px-4 pt-7 pb-3" borderColor={highlight ? accent : C.orange}>
      <BracketLabel color={accent}>{label}</BracketLabel>
      <Gauge size={16} color={accent} className="absolute top-2 right-2 opacity-80" />
      <div className="flex items-baseline gap-1.5">
        <span className={`text-3xl font-black tabular-nums ${highlight ? "wdi-glow" : ""}`} style={{ color: highlight ? accent : C.ink }}>{value}</span>
        <span className="text-sm font-bold uppercase" style={{ color: C.muted }}>/KM</span>
      </div>
      {note && <div className="mt-1 text-[10px] font-bold uppercase tracking-[0.15em]" style={{ color: accent }}>{note}</div>}
    </Panel>
  );
}
function HeartRateCard({ bpm, maxHr, berserk }) {
  const zone = maxHr ? bpm / maxHr : null;
  const accent = berserk ? C.red : zone && zone >= 0.88 ? C.red : zone && zone >= 0.8 ? C.yellow : C.green;
  return (
    <Panel className="px-4 pt-7 pb-3" borderColor={accent}>
      <BracketLabel color={accent}>HEART RATE</BracketLabel>
      <HeartPulse size={18} color={accent} className={`absolute top-2 right-2 ${berserk ? "wdi-heartbeat" : ""}`} />
      <div className="flex items-baseline gap-1.5">
        <span className={`text-3xl font-black tabular-nums ${berserk ? "wdi-heartbeat inline-block" : ""}`} style={{ color: accent }}>
          {bpm != null ? Math.round(bpm) : "--"}
        </span>
        <span className="text-sm font-bold uppercase" style={{ color: C.muted }}>BPM AVG</span>
      </div>
      <div className="mt-1 text-[10px] font-bold uppercase tracking-[0.15em]" style={{ color: accent }}>
        {berserk ? "ANAEROBIC ZONE · REDLINE" : maxHr ? `${Math.round((zone || 0) * 100)}% OF MAX HR (${maxHr})` : "HEART-RATE ZONE"}
      </div>
    </Panel>
  );
}
function PerformancePanel({ data, berserk }) {
  const savedSec = Math.round((data.avg_actual_pace - data.avg_weather_adjusted_pace) * 60);
  return (
    <div className="flex flex-col gap-3">
      <SectionHeader icon={Activity}>PACE & HEART RATE</SectionHeader>
      <PaceCard label="ACTUAL PACE" value={formatPace(data.avg_actual_pace)} note="AS RUN, ON THE CLOCK" />
      <PaceCard label="WEATHER-ADJUSTED PACE" value={formatPace(data.avg_weather_adjusted_pace)} accent={C.green} highlight
        note={`≈ ${savedSec}s/km CREDITED FOR WEATHER`} />
      <HeartRateCard bpm={data.heart_rate} maxHr={data.max_hr} berserk={berserk} />
    </div>
  );
}

/* ===================== BASELINE SLIDER (interactive) ===================== */
function BaselineControl({ baseline, engineBaseline, onChange }) {
  return (
    <Panel className="w-full max-w-[460px] mx-auto mt-5 px-4 pt-7 pb-3">
      <BracketLabel>BASELINE PACE — PERFECT-DAY REFERENCE</BracketLabel>
      <div className="flex items-center gap-3">
        <input type="range" min={5} max={8.5} step={0.05} value={baseline}
          onChange={(e) => onChange(parseFloat(e.target.value))}
          className="wdi-range flex-1" style={{ accentColor: C.orange }} />
        <span className="font-mono font-black text-lg tabular-nums w-16 text-right" style={{ color: C.orange }}>{formatPace(baseline)}</span>
        <button onClick={() => onChange(engineBaseline)} title="Reset to engine baseline"
          className="p-1.5 transition-colors hover:bg-[#1c1c22]" style={{ border: "1px solid #1c1c22" }}>
          <RotateCcw size={14} color={C.muted} />
        </button>
      </div>
      <div className="mt-1.5 text-[9px] font-bold uppercase tracking-[0.15em]" style={{ color: C.muted }}>
        DRAG TO SET YOUR IDEAL-CONDITIONS PACE — SCORE RECALCULATES LIVE
      </div>
    </Panel>
  );
}

/* ========================= ACTIVITY LOG ========================= */
function buildLog(data) {
  const w = data.conditions, score = data.at_field_resonance_score, wpf = data.weather_penalty_factor;
  const m = statusMeta(data.status_code);
  const t = (h, mm) => `${pad2(h)}:${pad2(mm)}`;
  return [
    { t: t(8, 0), tone: "ok", msg: "RUN DATA LOADED FROM GARMIN CONNECT" },
    { t: t(8, 2), tone: "info", msg: "WEATHER-ADJUSTMENT ENGINE ONLINE" },
    { t: t(8, 5), tone: (w.temp_c > 15 || w.temp_c < 5) ? "warn" : "info",
      msg: `TEMPERATURE ${w.temp_c.toFixed(1)}°C — ${w.temp_c > 15 ? "ABOVE IDEAL RANGE" : w.temp_c < 5 ? "BELOW IDEAL RANGE" : "WITHIN IDEAL RANGE"}` },
    { t: t(8, 7), tone: w.wind_kmh > 12 ? "warn" : "info", msg: `WIND ${w.wind_kmh.toFixed(1)} KM/H RECORDED` },
    { t: t(8, 9), tone: w.humidity_pct > 70 ? "warn" : "info", msg: `HUMIDITY ${w.humidity_pct.toFixed(0)}% — COOLING ${w.humidity_pct > 70 ? "IMPAIRED" : "NORMAL"}` },
    { t: t(8, 11), tone: "info", msg: `WEATHER PENALTY: +${wpf.toFixed(2)} MIN/KM ADDED TO RAW PACE` },
    { t: t(8, 13), tone: m.critical ? "alert" : score >= 85 ? "ok" : "info",
      msg: m.critical ? "PACE FELL BELOW BASELINE — UNDERPERFORMING" : `DEFIANCE SCORE: ${score.toFixed(1)}%` },
    { t: t(8, 15), tone: m.berserk ? "alert" : "info", msg: m.berserk ? "HEART RATE IN ANAEROBIC REDLINE" : `RESULT: ${m.label}` },
  ];
}
const TONE = { ok: C.green, info: C.orange, warn: C.yellow, alert: C.red };
function ActivityLog({ data }) {
  const lines = useMemo(() => buildLog(data), [data]);
  const Row = ({ l }) => (
    <div className="flex items-start gap-3 py-0.5 text-[11px] font-mono leading-relaxed">
      <span className="shrink-0 font-black tabular-nums" style={{ color: C.muted }}>{l.t}</span>
      <span className="shrink-0" style={{ color: TONE[l.tone] }}>{"›"}</span>
      <span className={l.tone === "alert" ? "wdi-blink" : ""} style={{ color: TONE[l.tone] }}>{l.msg}</span>
    </div>
  );
  return (
    <Panel className="px-4 pt-7 pb-2 overflow-hidden">
      <BracketLabel>ACTIVITY LOG</BracketLabel>
      <span className="absolute top-2 right-3 flex items-center gap-1.5 text-[9px] font-black uppercase tracking-[0.2em]" style={{ color: C.green }}>
        <span className="w-1.5 h-1.5 rounded-full" style={{ background: C.green, boxShadow: `0 0 6px ${C.green}` }} /> LIVE
      </span>
      <div className="relative h-[104px] overflow-hidden">
        <div className="wdi-track">{[...lines, ...lines].map((l, i) => <Row l={l} key={i} />)}</div>
        <div className="pointer-events-none absolute inset-x-0 top-0 h-6" style={{ background: "linear-gradient(#0A0A0C,transparent)" }} />
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-6" style={{ background: "linear-gradient(transparent,#0A0A0C)" }} />
      </div>
    </Panel>
  );
}

/* =============================== ROOT =============================== */
export default function ATFieldDashboard({ runs = RUNS, onLogout }) {
  const [selectedId, setSelectedId] = useState(runs[0].activity_id);
  const [filter, setFilter] = useState("ALL");
  const run = runs.find((r) => r.activity_id === selectedId) || runs[0];
  const [baseline, setBaseline] = useState(run.baseline_pace);
  useEffect(() => { setBaseline(run.baseline_pace); }, [selectedId, run.baseline_pace]);

  // live-recomputed from the baseline slider
  const score = resonanceScore(run.avg_weather_adjusted_pace, baseline);
  const status = run.anomalies?.berserk ? "CODE_BERSERK" : classifyStatus(score);
  const meta = statusMeta(status);
  const berserk = !!meta.berserk;
  const data = { ...run, at_field_resonance_score: score, status_code: status, baseline_pace: baseline };

  return (
    <div className="min-h-screen w-full bg-black text-[#F2F2F4] p-3 sm:p-5 font-sans"
      style={{ backgroundImage: "linear-gradient(rgba(255,102,0,0.025) 1px,transparent 1px),linear-gradient(90deg,rgba(255,102,0,0.025) 1px,transparent 1px)", backgroundSize: "44px 44px" }}>
      <style>{KEYFRAMES}</style>
      <div className="mx-auto max-w-[1400px] flex flex-col gap-4">
        <TacticalHeader status={status} />
        <RunSelector runs={runs} selectedId={selectedId} onSelect={setSelectedId} filter={filter} onFilter={setFilter} />
        <SessionPanel run={run} />

        <main className="grid grid-cols-1 lg:grid-cols-[300px_1fr_300px] gap-4 items-start">
          <WeatherPanel conditions={data.conditions} wpf={data.wpf_breakdown} />

          <Panel className="px-4 py-6 flex flex-col items-center justify-center min-h-[420px]">
            <CornerTicks color={meta.critical ? C.red : C.orange} />
            <Visualizer score={score} status={status} />
            <div className="mt-5 flex items-center gap-2 text-[10px] font-black uppercase tracking-[0.2em]" style={{ color: C.muted }}>
              <Zap size={12} color={C.orange} /> WEATHER PENALTY +{data.weather_penalty_factor.toFixed(2)} MIN/KM
            </div>
            <BaselineControl baseline={baseline} engineBaseline={run.baseline_pace} onChange={setBaseline} />
          </Panel>

          <PerformancePanel data={data} berserk={berserk} />
        </main>

        <ActivityLog data={data} />

        <footer className="flex items-center justify-center gap-3 text-[9px] font-bold uppercase tracking-[0.3em] py-1" style={{ color: C.muted }}>
          <span>WEATHER DEFIANCE INDEX · RUNNING PERFORMANCE ANALYZER · DATA: GARMIN CONNECT</span>
          {onLogout && (
            <button onClick={onLogout} className="px-2 py-0.5 border font-black tracking-[0.2em]"
              style={{ borderColor: `${C.red}66`, color: C.red }}>
              DISCONNECT
            </button>
          )}
        </footer>
      </div>
    </div>
  );
}
