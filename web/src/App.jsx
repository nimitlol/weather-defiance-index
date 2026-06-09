/**
 * App — auth gate in front of the dashboard.
 *
 * On mount, checks /api/me. Renders:
 *   not authenticated -> <Login/>
 *   checking / syncing -> <LoadingScreen/>
 *   fetch error / 401  -> <ErrorScreen/>
 *   no runs            -> <EmptyScreen/>
 *   ok                 -> <ATFieldDashboard runs={…}/>
 */
import React, { useCallback, useEffect, useState } from "react";
import ATFieldDashboard from "./ATFieldDashboard.jsx";
import { Login, LoadingScreen, ErrorScreen, EmptyScreen } from "./screens.jsx";
import { fetchMe, fetchRuns, startGarminLogin, disconnect } from "./api.js";

export default function App() {
  const [phase, setPhase] = useState("checking"); // checking | login | loading | error | empty | ready
  const [runs, setRuns] = useState([]);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setPhase("checking");
    setError("");
    try {
      const me = await fetchMe();
      if (!me.authenticated) {
        setPhase("login");
        return;
      }
      setPhase("loading");
      const data = await fetchRuns();
      setRuns(data);
      setPhase(data.length ? "ready" : "empty");
    } catch (e) {
      if (e.status === 401) {
        setPhase("login");
      } else {
        setError(e.message);
        setPhase("error");
      }
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const onLogout = useCallback(async () => {
    // DISCONNECT = revoke + delete the user's stored tokens and runs.
    await disconnect();
    setRuns([]);
    setPhase("login");
  }, []);

  switch (phase) {
    case "login":
      return <Login onLogin={startGarminLogin} />;
    case "loading":
    case "checking":
      return <LoadingScreen label={phase === "loading" ? "SYNCING" : "ESTABLISHING LINK"} />;
    case "error":
      return <ErrorScreen message={error} onRetry={load} />;
    case "empty":
      return <EmptyScreen onLogout={onLogout} />;
    case "ready":
      return <ATFieldDashboard runs={runs} onLogout={onLogout} />;
    default:
      return null;
  }
}
