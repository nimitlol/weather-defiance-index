/**
 * Auth + status screens — NERV-issue styling, shared with the dashboard via theme.js.
 *   Login        — "AUTHENTICATE WITH GARMIN" gate
 *   LoadingScreen — boot/sync animation
 *   ErrorScreen   — FIELD_COLLAPSE-style failure with retry
 *   EmptyScreen   — authenticated but no synced activities
 */
import React from "react";
import { Radio, AlertTriangle, Activity } from "lucide-react";
import { C, KEYFRAMES } from "./theme.js";

const GRID = {
  backgroundImage:
    "linear-gradient(rgba(255,102,0,0.025) 1px,transparent 1px),linear-gradient(90deg,rgba(255,102,0,0.025) 1px,transparent 1px)",
  backgroundSize: "44px 44px",
};

function Shell({ children }) {
  return (
    <div className="min-h-screen w-full bg-black text-[#F2F2F4] flex items-center justify-center p-5 font-sans" style={GRID}>
      <style>{KEYFRAMES}</style>
      <div className="relative bg-[#0A0A0C] w-full max-w-md px-8 py-10" style={{ border: `1px solid ${C.orange}` }}>
        <Ticks color={C.orange} />
        {children}
      </div>
    </div>
  );
}

function Ticks({ color }) {
  const t = "absolute w-3 h-3", s = { borderColor: color };
  return (
    <>
      <span className={`${t} top-0 left-0 border-t border-l`} style={s} />
      <span className={`${t} top-0 right-0 border-t border-r`} style={s} />
      <span className={`${t} bottom-0 left-0 border-b border-l`} style={s} />
      <span className={`${t} bottom-0 right-0 border-b border-r`} style={s} />
    </>
  );
}

export function Login({ onLogin }) {
  return (
    <Shell>
      <div className="flex flex-col items-center text-center gap-6">
        <Radio size={40} color={C.orange} className="wdi-glow" />
        <div>
          <h1 className="text-2xl font-black uppercase tracking-[0.18em]" style={{ color: C.ink }}>
            A.T. FIELD
          </h1>
          <p className="mt-1 text-[10px] font-black uppercase tracking-[0.3em]" style={{ color: C.orange }}>
            WEATHER DEFIANCE INDEX
          </p>
        </div>
        <p className="text-[11px] leading-relaxed uppercase tracking-[0.12em]" style={{ color: C.muted }}>
          AUTHENTICATE WITH GARMIN CONNECT TO SYNC YOUR RUNS AND RESOLVE YOUR
          A.T. FIELD RESONANCE.
        </p>
        <button
          onClick={onLogin}
          className="w-full py-3 font-black uppercase tracking-[0.2em] text-sm transition-colors"
          style={{ background: C.orange, color: C.void }}
        >
          AUTHENTICATE WITH GARMIN
        </button>
      </div>
    </Shell>
  );
}

export function LoadingScreen({ label = "SYNCING" }) {
  return (
    <Shell>
      <div className="flex flex-col items-center text-center gap-5">
        <Activity size={36} color={C.orange} className="wdi-heartbeat" />
        <p className="text-sm font-black uppercase tracking-[0.3em] wdi-blink" style={{ color: C.orange }}>
          {label}<span className="wdi-clock-sep">...</span>
        </p>
      </div>
    </Shell>
  );
}

export function ErrorScreen({ message, onRetry }) {
  return (
    <Shell>
      <div className="flex flex-col items-center text-center gap-5">
        <AlertTriangle size={36} color={C.red} className="wdi-flashred" />
        <p className="text-sm font-black uppercase tracking-[0.25em]" style={{ color: C.red }}>
          FIELD COLLAPSE
        </p>
        <p className="text-[11px] uppercase tracking-[0.12em]" style={{ color: C.muted }}>
          {message || "SYNC FAILED. CONNECTION TO GARMIN LOST."}
        </p>
        {onRetry && (
          <button
            onClick={onRetry}
            className="px-5 py-2 font-black uppercase tracking-[0.2em] text-xs"
            style={{ border: `1px solid ${C.orange}`, color: C.orange }}
          >
            RE-ESTABLISH
          </button>
        )}
      </div>
    </Shell>
  );
}

export function EmptyScreen({ onLogout }) {
  return (
    <Shell>
      <div className="flex flex-col items-center text-center gap-5">
        <Activity size={36} color={C.muted} />
        <p className="text-sm font-black uppercase tracking-[0.25em]" style={{ color: C.ink }}>
          NO ACTIVITIES SYNCED
        </p>
        <p className="text-[11px] uppercase tracking-[0.12em]" style={{ color: C.muted }}>
          NO RUNS FOUND ON THIS GARMIN ACCOUNT YET.
        </p>
        {onLogout && (
          <button
            onClick={onLogout}
            className="px-5 py-2 font-black uppercase tracking-[0.2em] text-xs"
            style={{ border: `1px solid ${C.red}66`, color: C.red }}
          >
            DISCONNECT
          </button>
        )}
      </div>
    </Shell>
  );
}
