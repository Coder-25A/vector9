"""Scaffold the Vector9 Next.js + TypeScript + Tailwind Visual Workbench in web/.

Preserves existing web/public/maps/ and web/public/data/ directories.

Usage:
    python scripts/scaffold_web.py
"""

from __future__ import annotations

import json
from pathlib import Path

FILES: dict[str, str] = {}

FILES["web/next.config.mjs"] = """/** @type {import('next').NextConfig} */
const nextConfig = {
  images: { unoptimized: true },
};
export default nextConfig;
"""

FILES["web/postcss.config.mjs"] = """const config = {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
};
export default config;
"""

FILES["web/tailwind.config.ts"] = """import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        v9: {
          bg: "#070b14",
          panel: "#0f172a",
          border: "#1e293b",
          cyan: "#00e5ff",
          amber: "#f59e0b",
          rose: "#f43f5e",
          emerald: "#10b981",
        },
      },
    },
  },
  plugins: [],
};
export default config;
"""

FILES["web/tsconfig.json"] = """{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": false,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
"""

FILES["web/src/app/globals.css"] = """@tailwind base;
@tailwind components;
@tailwind utilities;

body {
  background-color: #070b14;
  color: #e2e8f0;
  font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

@media print {
  body { background: #ffffff; color: #0f172a; }
  .no-print { display: none !important; }
}
"""

FILES["web/src/app/layout.tsx"] = """import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Vector9 — VALORANT & Game Changers Tactical Scouting",
  description: "Visual-first pre-match utility placement, linked setup co-occurrence, and Operator/Odin scouting.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
"""

FILES["web/src/domain/types.ts"] = """export interface MapSummary {
  map: string;
  displayName: string;
  matches: number;
}

export interface TeamIndexEntry {
  teamId: string;
  name: string;
  isHistoricalCloud9: boolean;
  maps: MapSummary[];
  totalRounds: number;
}

export interface IndexPayload {
  generatedAtUtc: string;
  seriesProcessed: number;
  teamsCount: number;
  qualityReport: Record<string, number>;
  teams: TeamIndexEntry[];
}

export interface TellCard {
  title: string;
  lowSampleFallback: boolean;
  rate: number;
  rounds: number;
  totalRounds: number;
  matches: number;
  wilsonLow: number;
  wilsonHigh: number;
  winRate: number;
  confidence: "High" | "Medium" | "Low";
  evidence: string;
  linkedSetup: string | null;
  falsifiability: string;
}

export interface UtilitySetup {
  agent: string;
  ability: string;
  callout: string;
  isSentinel: boolean;
  evidence: string;
  rounds: number;
  totalRounds: number;
  matches: number;
  rate: number;
  wilsonLow: number;
  wilsonHigh: number;
  winRate: number;
  confidence: "High" | "Medium" | "Low";
  u: number;
  v: number;
  topPhase: string;
}

export interface LinkedSetup {
  agent: string;
  ability: string;
  trapCallout: string;
  opCallout: string;
  k: number;
  n: number;
  matches: number;
  rate: number;
  confidence: "High" | "Medium" | "Low";
}

export interface OpAnchor {
  callout: string;
  rounds: number;
  matches: number;
  winRate: number;
  u: number;
  v: number;
  topPlayer: string;
  evidence: string;
}

export interface Sightline {
  weapon: string;
  player: string;
  agent: string;
  ku: number;
  kv: number;
  vu: number;
  vv: number;
  window: string;
}

export interface SideData {
  rounds: number;
  matches: number;
  adaptation: {
    label: string;
    repeatAfterLossRate: number | null;
    sample: number;
  };
  tellCards: TellCard[];
  utilitySetups: UtilitySetup[];
  linkedSetups: LinkedSetup[];
  operator: {
    eligibleRounds: number;
    heldRounds: number;
    presenceRate: number;
    postEcoOpRate: number | null;
    postEcoSample: number;
    nonEcoOpRate: number | null;
    odinEligibleRounds: number;
    odinHeldRounds: number;
    anchors: OpAnchor[];
    killWindows: Record<string, number>;
    sightlines: Sightline[];
  };
}

export interface MapData {
  map: string;
  displayName: string;
  minimapPath: string;
  matches: number;
  precision5HzPct: number;
  sides: Partial<Record<"defender" | "attacker", SideData>>;
}

export interface TeamPayload {
  teamId: string;
  name: string;
  isHistoricalCloud9: boolean;
  maps: Record<string, MapData>;
}
"""

FILES["web/src/domain/counterSim.ts"] = """import type { OpAnchor, Sightline, UtilitySetup } from "./types";

/**
 * Pure TypeScript 2D geometric counter-smoke simulator.
 * Standard VALORANT smoke radius (~450 cm) is approx 0.034 in normalized [0, 1] map space.
 * Note: 2D sightline geometry only — does not model 3D wall occlusion meshes.
 */
export const DEFAULT_SMOKE_RADIUS_UV = 0.036;

export function pointToSegmentDist(
  px: number,
  py: number,
  x1: number,
  y1: number,
  x2: number,
  y2: number
): number {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const lenSq = dx * dx + dy * dy;
  if (lenSq === 0) return Math.hypot(px - x1, py - y1);
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / lenSq));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

export interface CounterSmokeResult {
  u: number;
  v: number;
  radius: number;
  deniedSightlines: number;
  totalSightlines: number;
  deniedPct: number;
  coveredAnchors: string[];
  nearbyTraps: string[];
}

export function evaluateCounterSmoke(
  u: number,
  v: number,
  sightlines: Sightline[],
  anchors: OpAnchor[],
  traps: UtilitySetup[],
  radius = DEFAULT_SMOKE_RADIUS_UV
): CounterSmokeResult {
  const opLines = sightlines.filter((s) => s.weapon === "operator");
  let denied = 0;
  for (const s of opLines) {
    if (pointToSegmentDist(u, v, s.ku, s.kv, s.vu, s.vv) <= radius) {
      denied += 1;
    }
  }
  const coveredAnchors = anchors
    .filter((a) => Math.hypot(u - a.u, v - a.v) <= radius * 1.4)
    .map((a) => a.callout);

  const nearbyTraps = traps
    .filter((t) => t.isSentinel && Math.hypot(u - t.u, v - t.v) <= radius * 1.6)
    .slice(0, 4)
    .map((t) => `${t.agent} ${t.ability} @ ${t.callout}`);

  return {
    u,
    v,
    radius,
    deniedSightlines: denied,
    totalSightlines: opLines.length,
    deniedPct: opLines.length > 0 ? Math.round((100 * denied) / opLines.length) : 0,
    coveredAnchors,
    nearbyTraps,
  };
}
"""

FILES["web/src/components/MinimapCanvas.tsx"] = """"use client";

import React, { useEffect, useRef } from "react";
import type { OpAnchor, Sightline, UtilitySetup } from "@/domain/types";
import { DEFAULT_SMOKE_RADIUS_UV } from "@/domain/counterSim";

interface Props {
  minimapPath: string;
  mapName: string;
  utilitySetups: UtilitySetup[];
  opAnchors: OpAnchor[];
  sightlines: Sightline[];
  showSentinelsOnly: boolean;
  showSightlines: boolean;
  smokePin: { u: number; v: number } | null;
  onMapClick: (u: number, v: number) => void;
}

export default function MinimapCanvas({
  minimapPath,
  mapName,
  utilitySetups,
  opAnchors,
  sightlines,
  showSentinelsOnly,
  showSightlines,
  smokePin,
  onMapClick,
}: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);

  useEffect(() => {
    const img = new Image();
    img.src = minimapPath;
    img.onload = () => {
      imgRef.current = img;
      draw();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [minimapPath]);

  const draw = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const size = Math.min(canvas.clientWidth || 640, 720);
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    ctx.fillStyle = "#070b14";
    ctx.fillRect(0, 0, size, size);

    if (imgRef.current) {
      ctx.globalAlpha = 0.92;
      ctx.drawImage(imgRef.current, 0, 0, size, size);
      ctx.globalAlpha = 1;
    }

    // 1. Operator kill sightlines (killer -> victim)
    if (showSightlines) {
      for (const s of sightlines) {
        if (s.weapon !== "operator") continue;
        ctx.beginPath();
        ctx.moveTo(s.ku * size, s.kv * size);
        ctx.lineTo(s.vu * size, s.vv * size);
        ctx.strokeStyle = "rgba(244, 63, 94, 0.45)";
        ctx.lineWidth = 1.6;
        ctx.stroke();
      }
    }

    // 2. Utility & Sentinel markers
    const visibleUtility = showSentinelsOnly
      ? utilitySetups.filter((u) => u.isSentinel)
      : utilitySetups.slice(0, 18);

    for (const u of visibleUtility) {
      const x = u.u * size;
      const y = u.v * size;
      const r = Math.max(5, Math.min(13, 4 + u.rate * 14));
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fillStyle = u.isSentinel ? "rgba(0, 229, 255, 0.85)" : "rgba(148, 163, 184, 0.65)";
      ctx.fill();
      ctx.strokeStyle = "#070b14";
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // 3. Operator buy-end anchors (amber diamonds)
    for (const a of opAnchors.slice(0, 6)) {
      const x = a.u * size;
      const y = a.v * size;
      const r = 8;
      ctx.beginPath();
      ctx.moveTo(x, y - r);
      ctx.lineTo(x + r, y);
      ctx.lineTo(x, y + r);
      ctx.lineTo(x - r, y);
      ctx.closePath();
      ctx.fillStyle = "rgba(245, 158, 11, 0.92)";
      ctx.fill();
      ctx.strokeStyle = "#070b14";
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // 4. Interactive Counter-Smoke pin
    if (smokePin) {
      const sx = smokePin.u * size;
      const sy = smokePin.v * size;
      const sr = DEFAULT_SMOKE_RADIUS_UV * size;
      ctx.beginPath();
      ctx.arc(sx, sy, sr, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(16, 185, 129, 0.25)";
      ctx.fill();
      ctx.setLineDash([4, 3]);
      ctx.strokeStyle = "#10b981";
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.setLineDash([]);
    }
  };

  useEffect(() => {
    draw();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [utilitySetups, opAnchors, sightlines, showSentinelsOnly, showSightlines, smokePin]);

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const u = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const v = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    onMapClick(u, v);
  };

  return (
    <div className="relative flex flex-col items-center rounded-xl border border-v9-border bg-v9-panel p-3">
      <div className="mb-2 flex w-full items-center justify-between text-xs text-slate-400">
        <span className="font-semibold text-slate-200">{mapName} — Click map to drop a Counter-Smoke pin</span>
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1"><span className="inline-block h-2.5 w-2.5 rounded-full bg-v9-cyan" />Sentinel</span>
          <span className="flex items-center gap-1"><span className="inline-block h-2.5 w-2.5 rotate-45 bg-v9-amber" />Op Anchor</span>
          <span className="flex items-center gap-1"><span className="inline-block h-0.5 w-3 bg-v9-rose" />Op Sightline</span>
        </div>
      </div>
      <canvas
        ref={canvasRef}
        onClick={handleClick}
        className="aspect-square w-full max-w-[660px] cursor-crosshair rounded-lg border border-slate-800"
      />
    </div>
  );
}
"""

FILES["web/src/components/TellCards.tsx"] = """"use client";

import React from "react";
import type { TellCard } from "@/domain/types";

interface Props {
  cards: TellCard[];
  adaptation: { label: string; repeatAfterLossRate: number | null; sample: number };
}

export default function TellCards({ cards, adaptation }: Props) {
  if (cards.length === 0) {
    return (
      <div className="rounded-xl border border-v9-border bg-v9-panel p-4 text-sm text-slate-400">
        Insufficient evidence for recurring habits on this map/side slice.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">Top Tell Cards (Max 3)</h2>
        <span className="rounded-full border border-slate-700 bg-slate-800/80 px-2.5 py-0.5 text-xs text-slate-200">
          After-Loss Adaptation:{" "}
          <strong className={adaptation.label === "Stubborn" ? "text-v9-rose" : adaptation.label === "Reactive" ? "text-v9-emerald" : "text-v9-amber"}>
            {adaptation.label}
          </strong>
          {adaptation.repeatAfterLossRate !== null ? ` (${Math.round(adaptation.repeatAfterLossRate * 100)}%, n=${adaptation.sample})` : ""}
        </span>
      </div>

      {cards.map((c, idx) => (
        <div key={idx} className="rounded-xl border border-v9-border bg-v9-panel p-4 shadow-sm">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h3 className="text-base font-semibold text-white">{c.title}</h3>
              <div className="mt-1 flex flex-wrap gap-1.5 text-[11px]">
                <span className="rounded bg-cyan-950/70 px-1.5 py-0.5 text-v9-cyan">{c.evidence}</span>
                <span className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">
                  {c.confidence} ({c.rounds}/{c.totalRounds} rds · {c.matches}m)
                </span>
                {c.lowSampleFallback && (
                  <span className="rounded bg-amber-950/80 px-1.5 py-0.5 text-v9-amber">Low-Sample Top Habit</span>
                )}
              </div>
            </div>
            <div className="text-right">
              <div className="text-xl font-bold text-v9-cyan">{Math.round(c.rate * 100)}%</div>
              <div className="text-[11px] text-slate-400">
                95% CI {Math.round(c.wilsonLow * 100)}–{Math.round(c.wilsonHigh * 100)}%
              </div>
            </div>
          </div>

          <div className="mt-2.5 flex items-center justify-between text-xs text-slate-300">
            <span>Round Win Rate when used: <strong className="text-white">{Math.round(c.winRate * 100)}%</strong></span>
          </div>

          {c.linkedSetup && (
            <div className="mt-2 rounded-lg border border-amber-500/30 bg-amber-950/25 px-2.5 py-1.5 text-xs text-amber-200">
              <strong>Linked Setup:</strong> {c.linkedSetup}
            </div>
          )}

          <p className="mt-2 text-[11px] text-slate-400">
            <strong>Falsifiability:</strong> {c.falsifiability}
          </p>
        </div>
      ))}
    </div>
  );
}
"""

FILES["web/src/components/OperatorPanel.tsx"] = """"use client";

import React from "react";
import type { SideData } from "@/domain/types";

export default function OperatorPanel({ operator }: { operator: SideData["operator"] }) {
  const pct = (v: number | null) => (v === null ? "N/A" : `${Math.round(v * 100)}%`);

  return (
    <div className="rounded-xl border border-v9-border bg-v9-panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-amber-300">Operator & Odin Profiler</h2>
        <span className="text-[11px] text-slate-400">In-game handles & team tendencies only</span>
      </div>

      <div className="grid grid-cols-3 gap-2 text-center">
        <div className="rounded-lg bg-slate-900/80 p-2">
          <div className="text-lg font-bold text-v9-amber">{pct(operator.presenceRate)}</div>
          <div className="text-[11px] text-slate-400">Op Presence ({operator.heldRounds}/{operator.eligibleRounds})</div>
        </div>
        <div className="rounded-lg bg-slate-900/80 p-2">
          <div className="text-lg font-bold text-white">{pct(operator.postEcoOpRate)}</div>
          <div className="text-[11px] text-slate-400">Post-Eco Op (n={operator.postEcoSample})</div>
        </div>
        <div className="rounded-lg bg-slate-900/80 p-2">
          <div className="text-lg font-bold text-slate-200">
            {operator.odinEligibleRounds > 0 ? `${Math.round((100 * operator.odinHeldRounds) / operator.odinEligibleRounds)}%` : "0%"}
          </div>
          <div className="text-[11px] text-slate-400">Odin ({operator.odinHeldRounds}/{operator.odinEligibleRounds})</div>
        </div>
      </div>

      {operator.anchors.length > 0 && (
        <div className="mt-3 space-y-1.5">
          <div className="text-xs font-medium text-slate-300">Top Buy-End Operator Anchors</div>
          {operator.anchors.slice(0, 4).map((a, i) => (
            <div key={i} className="flex items-center justify-between rounded bg-slate-900/60 px-2.5 py-1.5 text-xs">
              <span className="text-slate-200">
                <strong>{a.callout}</strong> <span className="text-slate-400">({a.topPlayer})</span>
              </span>
              <span className="text-slate-300">
                {a.rounds} rds ({a.matches}m) · WR {Math.round(a.winRate * 100)}%
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
"""

FILES["web/src/app/page.tsx"] = """"use client";

import React, { useEffect, useMemo, useState } from "react";
import MinimapCanvas from "@/components/MinimapCanvas";
import TellCards from "@/components/TellCards";
import OperatorPanel from "@/components/OperatorPanel";
import { evaluateCounterSmoke } from "@/domain/counterSim";
import type { IndexPayload, TeamPayload } from "@/domain/types";

export default function HomePage() {
  const [index, setIndex] = useState<IndexPayload | null>(null);
  const [selectedTeamId, setSelectedTeamId] = useState<string>("");
  const [teamData, setTeamData] = useState<TeamPayload | null>(null);
  const [selectedMap, setSelectedMap] = useState<string>("");
  const [side, setSide] = useState<"defender" | "attacker">("defender");
  const [showSentinelsOnly, setShowSentinelsOnly] = useState<boolean>(true);
  const [showSightlines, setShowSightlines] = useState<boolean>(true);
  const [smokePin, setSmokePin] = useState<{ u: number; v: number } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/data/index.json")
      .then((r) => {
        if (!r.ok) throw new Error("Run `python pipeline/build_mvp_data.py --top-teams 10` to generate local aggregates.");
        return r.json();
      })
      .then((data: IndexPayload) => {
        setIndex(data);
        const c9 = data.teams.find((t) => t.name.toLowerCase() === "cloud9") || data.teams[0];
        if (c9) setSelectedTeamId(c9.teamId);
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selectedTeamId) return;
    setSmokePin(null);
    fetch(`/data/teams/${selectedTeamId}.json`)
      .then((r) => r.json())
      .then((data: TeamPayload) => {
        setTeamData(data);
        const maps = Object.keys(data.maps);
        if (maps.length > 0 && !data.maps[selectedMap]) {
          const preferred = maps.includes("haven") ? "haven" : maps[0];
          setSelectedMap(preferred);
        }
      })
      .catch((err) => setError(err.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedTeamId]);

  const mapData = teamData?.maps[selectedMap] || null;
  const sideData = mapData?.sides[side] || null;

  const smokeResult = useMemo(() => {
    if (!smokePin || !sideData) return null;
    return evaluateCounterSmoke(
      smokePin.u,
      smokePin.v,
      sideData.operator.sightlines,
      sideData.operator.anchors,
      sideData.utilitySetups
    );
  }, [smokePin, sideData]);

  const jumpToTeam = (keyword: string) => {
    const found = index?.teams.find((t) => t.name.toLowerCase() === keyword);
    if (found) setSelectedTeamId(found.teamId);
  };

  if (error) {
    return (
      <main className="mx-auto max-w-2xl p-8 text-center">
        <h1 className="text-2xl font-bold text-v9-cyan">Vector9</h1>
        <p className="mt-3 rounded-lg border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">{error}</p>
      </main>
    );
  }

  if (!index || !teamData || !mapData) {
    return <main className="p-8 text-center text-sm text-slate-400">Loading Vector9 scouting aggregates...</main>;
  }

  return (
    <div className="mx-auto max-w-[1440px] px-4 py-4">
      {/* Top Bar: 4 primary controls */}
      <header className="no-print mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-v9-border bg-v9-panel px-4 py-3">
        <div className="flex items-center gap-3">
          <span className="text-xl font-black tracking-tight text-v9-cyan">VECTOR9</span>
          <span className="hidden text-xs text-slate-400 sm:inline">
            {index.seriesProcessed} valid GRID series · {index.teamsCount} pro teams
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedTeamId}
            onChange={(e) => setSelectedTeamId(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-sm text-white"
          >
            {index.teams.map((t) => (
              <option key={t.teamId} value={t.teamId}>
                {t.name} ({t.totalRounds} rds)
              </option>
            ))}
          </select>

          <select
            value={selectedMap}
            onChange={(e) => {
              setSelectedMap(e.target.value);
              setSmokePin(null);
            }}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-sm text-white"
          >
            {Object.values(teamData.maps).map((m) => (
              <option key={m.map} value={m.map}>
                {m.displayName} ({m.matches}m)
              </option>
            ))}
          </select>

          <div className="flex overflow-hidden rounded-lg border border-slate-700">
            {(["defender", "attacker"] as const).map((s) => (
              <button
                key={s}
                onClick={() => {
                  setSide(s);
                  setSmokePin(null);
                }}
                className={`px-3 py-1.5 text-xs font-semibold uppercase ${
                  side === s ? "bg-v9-cyan text-slate-950" : "bg-slate-900 text-slate-300"
                }`}
              >
                {s}
              </button>
            ))}
          </div>

          <button
            onClick={() => jumpToTeam("cloud9")}
            className="rounded-lg border border-cyan-500/40 bg-cyan-950/40 px-2.5 py-1.5 text-xs font-medium text-v9-cyan hover:bg-cyan-900/50"
          >
            C9 Archive
          </button>
          <button
            onClick={() => jumpToTeam("cloud9 gc")}
            className="rounded-lg border border-cyan-500/40 bg-cyan-950/40 px-2.5 py-1.5 text-xs font-medium text-v9-cyan hover:bg-cyan-900/50"
          >
            C9 GC
          </button>
          <button
            onClick={() => window.print()}
            className="rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-slate-700"
          >
            Print Brief
          </button>
        </div>
      </header>

      {/* Main 65 / 35 Visual Workbench */}
      <main className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <section className="lg:col-span-7 xl:col-span-8 space-y-3">
          <div className="no-print flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
            <div className="flex items-center gap-3">
              <label className="flex cursor-pointer items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={showSentinelsOnly}
                  onChange={(e) => setShowSentinelsOnly(e.target.checked)}
                />
                Sentinels Only
              </label>
              <label className="flex cursor-pointer items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={showSightlines}
                  onChange={(e) => setShowSightlines(e.target.checked)}
                />
                Operator Sightlines
              </label>
              {smokePin && (
                <button onClick={() => setSmokePin(null)} className="text-v9-emerald underline">
                  Clear Smoke Pin
                </button>
              )}
            </div>
            <span className="text-slate-400">
              {sideData ? `${sideData.rounds} rounds · ${sideData.matches} matches` : "0 rounds"} · 5 Hz Share: {mapData.precision5HzPct}%
            </span>
          </div>

          <MinimapCanvas
            minimapPath={mapData.minimapPath}
            mapName={`${teamData.name} — ${mapData.displayName} (${side})`}
            utilitySetups={sideData?.utilitySetups || []}
            opAnchors={sideData?.operator.anchors || []}
            sightlines={sideData?.operator.sightlines || []}
            showSentinelsOnly={showSentinelsOnly}
            showSightlines={showSightlines}
            smokePin={smokePin}
            onMapClick={(u, v) => setSmokePin({ u, v })}
          />

          {smokeResult && (
            <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/25 p-3 text-xs text-emerald-100">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong>
                  Counter-Smoke Impact: Denies {smokeResult.deniedPct}% ({smokeResult.deniedSightlines}/{smokeResult.totalSightlines}) of observed Operator kill sightlines
                </strong>
                <span className="text-[11px] text-emerald-300/80">2D sightline geometry — no wall-occlusion mesh</span>
              </div>
              {smokeResult.coveredAnchors.length > 0 && (
                <div className="mt-1 text-emerald-200">Covers Op Anchor(s): {smokeResult.coveredAnchors.join(", ")}</div>
              )}
              {smokeResult.nearbyTraps.length > 0 && (
                <div className="mt-1 text-emerald-200">Near Sentinel Setup(s): {smokeResult.nearbyTraps.join(" · ")}</div>
              )}
            </div>
          )}
        </section>

        <aside className="lg:col-span-5 xl:col-span-4 space-y-4">
          {sideData && <TellCards cards={sideData.tellCards} adaptation={sideData.adaptation} />}
          {sideData && <OperatorPanel operator={sideData.operator} />}
        </aside>
      </main>

      <footer className="mt-6 border-t border-v9-border pt-3 text-[11px] text-slate-500">
        Match data is provided by GRID. GRID event feeds are © GRID eSports GmbH and Riot Games, Inc.; supplements/indexes/metadata are © 2026 Cloud9 Esports, Inc. VALORANT is a trademark of Riot Games, Inc. Independent hackathon project — not endorsed by Cloud9, JetBrains, or Riot Games.
      </footer>
    </div>
  );
}
"""


def main() -> None:
    for rel, content in FILES.items():
        p = Path(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    pkg_path = Path("web/package.json")
    if pkg_path.exists():
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        pkg["name"] = "vector9-web"
        pkg["private"] = True
        pkg["scripts"] = {
            "dev": "next dev",
            "build": "next build",
            "start": "next start",
            "typecheck": "tsc --noEmit",
            "lint": "next lint",
        }
        pkg_path.write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")

    print(f"Scaffolded {len(FILES)} Next.js/TS files + updated web/package.json.")


if __name__ == "__main__":
    main()