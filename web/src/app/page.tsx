"use client";

import React, { useEffect, useMemo, useState } from "react";
import MinimapCanvas from "@/components/MinimapCanvas";
import TellCards from "@/components/TellCards";
import OperatorPanel from "@/components/OperatorPanel";
import { evaluateCounterSmoke } from "@/domain/counterSim";
import { detectCollisions } from "@/domain/collision";
import type { FloorFilter } from "@/domain/floorFilter";
import type { IndexPayload, TeamPayload } from "@/domain/types";

type WorkbenchMode = "scout" | "collision";

export default function HomePage() {
  const [index, setIndex] = useState<IndexPayload | null>(null);
  const [selectedTeamId, setSelectedTeamId] = useState<string>("");
  const [teamData, setTeamData] = useState<TeamPayload | null>(null);
  const [attackingTeamId, setAttackingTeamId] = useState<string>("");
  const [attackingTeamData, setAttackingTeamData] = useState<TeamPayload | null>(null);
  const [selectedMap, setSelectedMap] = useState<string>("");
  const [side, setSide] = useState<"defender" | "attacker">("defender");
  const [mode, setMode] = useState<WorkbenchMode>("scout");
  const [floorFilter, setFloorFilter] = useState<FloorFilter>("All");
  const [showSentinelsOnly, setShowSentinelsOnly] = useState<boolean>(true);
  const [showSightlines, setShowSightlines] = useState<boolean>(true);
  const [smokePin, setSmokePin] = useState<{ u: number; v: number } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const selectTeam = (teamId: string) => {
    setSmokePin(null);
    setSelectedTeamId(teamId);
  };

  const attackingTeamOptions = index?.teams.filter((team) => team.teamId !== selectedTeamId) || [];
  const activeAttackingTeamId = attackingTeamOptions.some((team) => team.teamId === attackingTeamId)
    ? attackingTeamId
    : attackingTeamOptions[0]?.teamId || "";

  useEffect(() => {
    fetch("/data/index.json")
      .then((r) => {
        if (!r.ok) throw new Error("Run `python pipeline/build_mvp_data.py --top-teams 10` to generate local aggregates.");
        return r.json();
      })
      .then((data: IndexPayload) => {
        setIndex(data);
        const cloud9 = data.teams.find((t) => t.name.toLowerCase() === "cloud9");
        const mibr = data.teams.find((t) => /mibr|made in brazil/i.test(t.name));
        const defendingTeam = cloud9 || mibr || data.teams[0];
        if (defendingTeam) {
          setSelectedTeamId(defendingTeam.teamId);
          const attackingTeam = [mibr, cloud9].find((team) => team && team.teamId !== defendingTeam.teamId)
            || data.teams.find((team) => team.teamId !== defendingTeam.teamId);
          if (attackingTeam) setAttackingTeamId(attackingTeam.teamId);
        }
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selectedTeamId) return;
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

  useEffect(() => {
    if (!activeAttackingTeamId) return;
    let active = true;
    fetch(`/data/teams/${activeAttackingTeamId}.json`)
      .then((response) => {
        if (!response.ok) throw new Error("Attacking team aggregate unavailable");
        return response.json();
      })
      .then((data: TeamPayload) => {
        if (active) setAttackingTeamData(data);
      })
      .catch(() => {
        if (active) setAttackingTeamData(null);
      });
    return () => {
      active = false;
    };
  }, [activeAttackingTeamId]);

  const mapData = teamData?.maps[selectedMap] || null;
  const activeSide = mode === "collision" ? "defender" : side;
  const sideData = mapData?.sides[activeSide] || null;
  const attackingPayload = attackingTeamData?.teamId === activeAttackingTeamId ? attackingTeamData : null;
  const attackingSideData = attackingPayload?.maps[selectedMap]?.sides.attacker || null;
  const attackSetups = useMemo(() => attackingSideData?.utilitySetups || [], [attackingSideData]);
  const collisionResult = useMemo(() => detectCollisions(attackSetups, {
    utilitySetups: sideData?.utilitySetups || [],
    sightlines: sideData?.operator.sightlines || [],
    anchors: sideData?.operator.anchors || [],
    tellCards: sideData?.tellCards || [],
  }), [attackSetups, sideData]);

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
    if (found) selectTeam(found.teamId);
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
          <div className="flex overflow-hidden rounded-lg border border-slate-700" role="group" aria-label="Workbench mode">
            {(["scout", "collision"] as const).map((nextMode) => (
              <button
                key={nextMode}
                type="button"
                aria-pressed={mode === nextMode}
                onClick={() => setMode(nextMode)}
                className={`px-2.5 py-1.5 text-xs font-medium ${mode === nextMode ? "bg-v9-cyan text-slate-950" : "bg-slate-900 text-slate-300 hover:text-white"}`}
              >
                {nextMode === "scout" ? "Scout Team" : "Attack vs. Defense Collision"}
              </button>
            ))}
          </div>
          <select
            value={selectedTeamId}
            onChange={(e) => selectTeam(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-sm text-white"
          >
            {index.teams.map((t) => (
              <option key={t.teamId} value={t.teamId}>
                {t.name} ({t.totalRounds} rds)
              </option>
            ))}
          </select>

          {mode === "collision" && (
            <label className="flex items-center gap-1.5 text-xs text-slate-300">
              <span>Attacking team</span>
              <select
                value={activeAttackingTeamId}
                onChange={(event) => setAttackingTeamId(event.target.value)}
                className="max-w-40 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-sm text-white"
              >
                {index.teams.filter((team) => team.teamId !== selectedTeamId).map((team) => (
                  <option key={team.teamId} value={team.teamId}>{team.name}</option>
                ))}
              </select>
            </label>
          )}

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

          {mode === "scout" && (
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
          )}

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
            mapName={`${teamData.name} — ${mapData.displayName} (${activeSide})`}
            utilitySetups={sideData?.utilitySetups || []}
            opAnchors={sideData?.operator.anchors || []}
            sightlines={sideData?.operator.sightlines || []}
            showSentinelsOnly={showSentinelsOnly}
            showSightlines={showSightlines}
            smokePin={smokePin}
            floorFilter={floorFilter}
            onFloorFilterChange={setFloorFilter}
            floorRefZ={mapData.floorRefZ}
            collisionItems={mode === "collision" ? collisionResult.items : []}
            onMapClick={(u, v) => setSmokePin({ u, v })}
          />

          {mode === "collision" && (
            <section className="rounded-xl border border-slate-700 bg-v9-panel p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong className="text-slate-100">Attack vs. Defense Collision</strong>
                <span className="text-slate-400">
                  {attackingPayload?.name || "Attacking team"} · {collisionResult.items.length} attack setups · {collisionResult.redCount} red · {collisionResult.greenCount} green
                </span>
              </div>
              {!attackingPayload ? (
                <p className="mt-2 text-slate-400">Loading attack aggregates, or none are available yet.</p>
              ) : !attackingSideData || attackSetups.length === 0 ? (
                <p className="mt-2 text-slate-400">0 attack setups for {mapData.displayName}; choose a team with attacker-side data on this map.</p>
              ) : (
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  {(["red", "green"] as const).map((status) => {
                    const flagged = collisionResult.items.filter((item) => item.status === status);
                    return (
                      <div key={status}>
                        <h3 className={`mb-1 font-semibold ${status === "red" ? "text-v9-rose" : "text-v9-emerald"}`}>
                          {status === "red" ? "Red Collisions" : "Green Exploits"} ({flagged.length})
                        </h3>
                        {flagged.length === 0 ? (
                          <p className="text-slate-500">None in the top observed attack setups.</p>
                        ) : (
                          <ul className="space-y-1.5">
                            {flagged.map(({ setup, reasons }) => (
                              <li key={`${setup.agent}-${setup.ability}-${setup.callout}`} className="text-slate-300">
                                <span className="font-medium text-slate-100">{setup.agent} {setup.ability} @ {setup.callout}</span>
                                <span className="ml-1 text-slate-400">({setup.rounds}/{setup.totalRounds} rds · {setup.matches}m · {setup.confidence})</span>
                                <span className="block text-[11px] text-slate-500">{reasons.join("; ")}</span>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
              <p className="mt-3 text-[11px] text-slate-500">2D sightline geometry — no wall-occlusion mesh. Sentinel cast positions are Placement Proxy (Deploy Pos), not confirmed trap landings.</p>
            </section>
          )}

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
