"use client";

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
