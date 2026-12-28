"use client";

import { useCallback, useEffect, useState } from "react";

type HealthResponse = {
  status: string;
  project: string;
  module: number;
};

type ConnectionState = "checking" | "connected" | "offline";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "") ||
  "http://localhost:8000";

export default function Home() {
  const [state, setState] = useState<ConnectionState>("checking");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const fetchHealthStatus = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/health`, {
        cache: "no-store",
      });

      if (!response.ok) {
        throw new Error(`Backend responded with HTTP ${response.status}`);
      }

      const data: HealthResponse = await response.json();
      setHealth(data);
      setErrorMessage(null);
      setState("connected");
    } catch (err) {
      setHealth(null);
      setState("offline");
      setErrorMessage(
        err instanceof Error
          ? `${err.message}. Start the FastAPI server with start.bat or uvicorn on port 8000.`
          : "Unable to reach the FastAPI backend. Make sure it is running on port 8000."
      );
    }
  }, []);

  const handleRefresh = useCallback(() => {
    setState("checking");
    setErrorMessage(null);
    void fetchHealthStatus();
  }, [fetchHealthStatus]);

  useEffect(() => {
    let active = true;

    fetch(`${API_BASE_URL}/api/health`, { cache: "no-store" })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`Backend responded with HTTP ${response.status}`);
        }
        return (await response.json()) as HealthResponse;
      })
      .then((data) => {
        if (!active) return;
        setHealth(data);
        setErrorMessage(null);
        setState("connected");
      })
      .catch((err) => {
        if (!active) return;
        setHealth(null);
        setState("offline");
        setErrorMessage(
          err instanceof Error
            ? `${err.message}. Start the FastAPI server with start.bat or uvicorn on port 8000.`
            : "Unable to reach the FastAPI backend. Make sure it is running on port 8000."
        );
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100 flex flex-col">
      <header className="border-b border-slate-200 dark:border-slate-800/80 bg-white/80 dark:bg-slate-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-600 text-sm font-bold text-white shadow-sm">
              CM
            </div>
            <div>
              <span className="text-lg font-semibold tracking-tight">
                CricMind AI
              </span>
              <span className="ml-2 rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-700 dark:text-emerald-400">
                Module 1
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs font-medium">
            <span
              className={`h-2.5 w-2.5 rounded-full ${
                state === "connected"
                  ? "bg-emerald-500"
                  : state === "checking"
                  ? "bg-amber-400 animate-pulse"
                  : "bg-rose-500"
              }`}
            />
            <span className="text-slate-600 dark:text-slate-300">
              API:{" "}
              {state === "connected"
                ? "Connected"
                : state === "checking"
                ? "Checking..."
                : "Offline"}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center px-6 py-16">
        <div className="max-w-2xl space-y-6">
          <p className="text-sm font-semibold uppercase tracking-widest text-emerald-600 dark:text-emerald-400">
            Cricket Intelligence Platform
          </p>
          <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
            CricMind AI
          </h1>
          <p className="text-base leading-relaxed text-slate-600 dark:text-slate-400 sm:text-lg">
            Monorepo workspace for player scouting, match analytics, auction
            optimization, and bilingual English/Malayalam cricket intelligence.
          </p>
        </div>

        <section className="mt-10 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-base font-semibold">Backend API Status</h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Endpoint:{" "}
                <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs text-slate-800 dark:bg-slate-800 dark:text-slate-200">
                  GET {API_BASE_URL}/api/health
                </code>
              </p>
            </div>

            <div className="flex items-center gap-3">
              <span
                className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${
                  state === "connected"
                    ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                    : state === "checking"
                    ? "bg-amber-500/15 text-amber-700 dark:text-amber-300"
                    : "bg-rose-500/15 text-rose-700 dark:text-rose-300"
                }`}
              >
                <span
                  className={`h-2 w-2 rounded-full ${
                    state === "connected"
                      ? "bg-emerald-500"
                      : state === "checking"
                      ? "bg-amber-500 animate-pulse"
                      : "bg-rose-500"
                  }`}
                />
                {state === "connected"
                  ? "Connected"
                  : state === "checking"
                  ? "Checking..."
                  : "Offline"}
              </span>

              <button
                type="button"
                onClick={handleRefresh}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              >
                Refresh
              </button>
            </div>
          </div>

          {state === "connected" && health && (
            <div className="mt-5 grid gap-3 border-t border-slate-200 pt-4 text-sm dark:border-slate-800 sm:grid-cols-3">
              <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-950/60">
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  Status
                </div>
                <div className="mt-1 font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                  {health.status}
                </div>
              </div>
              <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-950/60">
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  Project
                </div>
                <div className="mt-1 font-semibold">{health.project}</div>
              </div>
              <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-950/60">
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  Module
                </div>
                <div className="mt-1 font-mono font-semibold">
                  {health.module}
                </div>
              </div>
            </div>
          )}

          {state === "offline" && errorMessage && (
            <div className="mt-5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200">
              <p className="font-medium">Backend is currently unreachable</p>
              <p className="mt-1 text-xs leading-relaxed opacity-90">
                {errorMessage}
              </p>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
