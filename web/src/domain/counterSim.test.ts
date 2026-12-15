import assert from "node:assert/strict";
import test from "node:test";
import { evaluateCounterSmoke, pointToSegmentDist } from "./counterSim.ts";
import type { OpAnchor, Sightline, UtilitySetup } from "./types";

function makeSightline(
  weapon: string,
  ku: number,
  kv: number,
  vu: number,
  vv: number
): Sightline {
  return {
    weapon,
    player: "Synthetic Player",
    agent: "Jett",
    ku,
    kv,
    vu,
    vv,
    window: "Synthetic Window",
  };
}

function makeAnchor(callout: string, u: number, v: number): OpAnchor {
  return {
    callout,
    rounds: 1,
    matches: 1,
    winRate: 0.5,
    u,
    v,
    topPlayer: "Synthetic Player",
    evidence: "Synthetic fixture",
  };
}

function makeTrap(
  agent: string,
  callout: string,
  isSentinel: boolean,
  u: number,
  v: number
): UtilitySetup {
  return {
    agent,
    ability: "Synthetic Utility",
    callout,
    isSentinel,
    evidence: "Synthetic fixture",
    rounds: 1,
    totalRounds: 1,
    matches: 1,
    rate: 1,
    wilsonLow: 0,
    wilsonHigh: 1,
    winRate: 0.5,
    confidence: "Low",
    u,
    v,
    topPhase: "Synthetic Phase",
  };
}

test("pointToSegmentDist measures interior, endpoint, and degenerate segments", () => {
  assert.equal(pointToSegmentDist(0.5, 0.3, 0, 0, 1, 0), 0.3);
  assert.equal(pointToSegmentDist(2, 1, 0, 0, 1, 0), Math.sqrt(2));
  assert.equal(pointToSegmentDist(2, 1, 1, 1, 1, 1), 1);
});

test("evaluateCounterSmoke counts operator lines and nearby synthetic utility", () => {
  const sightlines = [
    makeSightline("operator", 0, 0, 1, 0),
    makeSightline("operator", 0, 0.14, 1, 0.14),
    makeSightline("operator", 0, 0.3, 1, 0.3),
    makeSightline("vandal", 0, 0.05, 1, 0.05),
  ];
  const anchors = [makeAnchor("A Site", 0.5, 0.18), makeAnchor("B Site", 0.5, 0.2)];
  const traps = [
    makeTrap("Cypher", "A Site", true, 0.5, 0.1),
    makeTrap("Jett", "A Site", false, 0.5, 0.1),
    makeTrap("Killjoy", "B Site", true, 0.5, 0.4),
  ];

  assert.deepEqual(
    evaluateCounterSmoke(0.5, 0.05, sightlines, anchors, traps, 0.1),
    {
      u: 0.5,
      v: 0.05,
      radius: 0.1,
      deniedSightlines: 2,
      totalSightlines: 3,
      deniedPct: 67,
      coveredAnchors: ["A Site"],
      nearbyTraps: ["Cypher Synthetic Utility @ A Site"],
    }
  );
});

test("evaluateCounterSmoke reports zero when there are no operator sightlines", () => {
  const result = evaluateCounterSmoke(
    0.5,
    0.5,
    [makeSightline("vandal", 0, 0, 1, 1)],
    [],
    []
  );

  assert.equal(result.deniedSightlines, 0);
  assert.equal(result.totalSightlines, 0);
  assert.equal(result.deniedPct, 0);
});