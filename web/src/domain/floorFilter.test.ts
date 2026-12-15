import assert from "node:assert/strict";
import test from "node:test";
import { filterByFloor } from "./floorFilter.ts";
import type { UtilitySetup } from "./types";

const setup = (ability: string, floorLayer?: UtilitySetup["floorLayer"]): UtilitySetup => ({
  agent: "jett",
  ability,
  callout: "A Site",
  isSentinel: false,
  evidence: "Cast Origin (Map Smoke)",
  rounds: 4,
  totalRounds: 10,
  matches: 2,
  rate: 0.4,
  wilsonLow: 0.17,
  wilsonHigh: 0.69,
  winRate: 0.5,
  confidence: "Low",
  u: 0.5,
  v: 0.5,
  topPhase: "BUY",
  floorLayer,
});

test("All includes tagged and legacy untagged setups", () => {
  const setups = [setup("smoke", "Ground"), setup("dash"), setup("updraft", "High")];

  assert.deepEqual(filterByFloor(setups, "All"), setups);
});

test("a specific floor includes only setups tagged for that layer", () => {
  const setups = [setup("smoke", "Ground"), setup("dash"), setup("updraft", "High")];

  assert.deepEqual(filterByFloor(setups, "High"), [setups[2]]);
  assert.deepEqual(filterByFloor(setups, "Mid"), []);
});