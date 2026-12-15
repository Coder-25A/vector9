"use client";

import React, { useState } from "react";
import type { TellCard } from "@/domain/types";
import { formatTellMetric, formatTellPercentage, type TellMetricMode } from "@/domain/tellMetrics";

interface Props {
  cards: TellCard[];
  adaptation: { label: string; repeatAfterLossRate: number | null; sample: number };
}

export default function TellCards({ cards, adaptation }: Props) {
  const [metricMode, setMetricMode] = useState<TellMetricMode>("frequency");

  if (cards.length === 0) {
    return (
      <div className="rounded-xl border border-v9-border bg-v9-panel p-4 text-sm text-slate-400">
        Insufficient evidence for recurring habits on this map/side slice.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">Top Tell Cards (Max 3)</h2>
          <div className="mt-2 inline-flex rounded-lg border border-slate-700 bg-slate-900 p-0.5" role="group" aria-label="Tell Card metric">
            {(["frequency", "winRate"] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                aria-pressed={metricMode === mode}
                onClick={() => setMetricMode(mode)}
                className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors ${
                  metricMode === mode ? "bg-cyan-900/80 text-v9-cyan" : "text-slate-400 hover:text-white"
                }`}
              >
                {mode === "frequency" ? "Frequency" : "Win Rate"}
              </button>
            ))}
          </div>
        </div>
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
                <span className={`rounded px-1.5 py-0.5 ${c.tag === "TELL+" ? "bg-emerald-950/80 text-v9-emerald" : c.tag === "TELL-" ? "bg-rose-950/80 text-v9-rose" : "bg-slate-800 text-slate-300"}`}>
                  {c.tag}
                </span>
                <span className="rounded bg-cyan-950/70 px-1.5 py-0.5 text-v9-cyan">{c.evidence}</span>
                <span className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">
                  {c.confidence} ({c.rounds}/{c.totalRounds} rds · {c.matches}m)
                </span>
                {c.lowSampleFallback && (
                  <span className="rounded bg-amber-950/80 px-1.5 py-0.5 text-v9-amber">Low-Sample Top Habit</span>
                )}
              </div>
            </div>
            <div className="min-w-24 text-right">
              {(() => {
                const metric = formatTellMetric(c, metricMode);
                return (
                  <>
                    <div className="text-[11px] text-slate-400">{metric.label}</div>
                    <div className="text-xl font-bold text-v9-cyan">{metric.value}</div>
                    <div className="text-[11px] text-slate-400">{metric.detail}</div>
                  </>
                );
              })()}
            </div>
          </div>

          {c.baselineCircuit && c.baselineRate !== null && (
            <div className="mt-2 text-[11px] text-slate-400">
              {c.baselineCircuit} baseline: {formatTellPercentage(c.baselineRate)} frequency · {c.baselineRounds} rounds
              {c.baselineWinRate !== null ? ` · ${formatTellPercentage(c.baselineWinRate)} win rate` : ""}
            </div>
          )}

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
