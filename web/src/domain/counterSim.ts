import type { OpAnchor, Sightline, UtilitySetup } from "./types";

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
