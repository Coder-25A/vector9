import assert from "node:assert/strict";
import test from "node:test";
import { detectCollisions } from "./collision.ts";
import type { OpAnchor, Sightline, TellCard, UtilitySetup } from "./types";

const setup = (ability: string, callout: string, u: number, v: number, rounds = 8, isSentinel = false): UtilitySetup => ({
  agent: isSentinel ? "cypher" : "jett",
  ability,
  callout,
  isSentinel,
  evidence: isSentinel ? "Placement Proxy (Deploy Pos)" : "Cast Origin (Map Smoke)",
  rounds,
  totalRounds: 20,
  matches: 3,
  rate: rounds / 20,
  wilsonLow: 0.2,
  wilsonHigh: 0.6,
  winRate: 0.5,
  confidence: "Medium",
  u,
  v,
  topPhase: "BUY",
  floorLayer: "Ground",
});

const tellCard = (title: string): TellCard => ({
  title,
  tag: "TELL-",
  lowSampleFallback: false,
  rate: 0,
  rounds: 0,
  totalRounds: 20,
  matches: 3,
  wilsonLow: 0,
  wilsonHigh: 0.2,
  winRate: null,
  baselineRate: 0.3,
  baselineWinRate: null,
  baselineRounds: 40,
  baselineCircuit: "VCT Americas",
  confidence: "Medium",
  evidence: "Cast Origin (Map Smoke)",
  linkedSetup: null,
  falsifiability: "Synthetic",
});

const line: Sightline = {
  weapon: "operator",
  player: "Synthetic",
  agent: "chamber",
  ku: 0.1,
  kv: 0.5,
  vu: 0.9,
  vv: 0.5,
  window: "0-20s",
};

const anchor: OpAnchor = {
  callout: "A Site",
  rounds: 5,
  matches: 2,
  winRate: 0.6,
  u: 0.9,
  v: 0.9,
  topPlayer: "Synthetic",
  evidence: "Buy-End Anchor",
};

test("flags attack setups near operator sightlines or traps red", () => {
  const nearLine = setup("dash", "Mid", 0.5, 0.52);
  const trap = setup("trapwire", "B Site", 0.8, 0.2, 4, true);
  const result = detectCollisions([nearLine], { utilitySetups: [trap], sightlines: [line], anchors: [], tellCards: [] });

  assert.equal(result.redCount, 1);
  assert.equal(result.items[0].status, "red");
  assert.ok(result.items[0].reasons.some((reason) => reason.includes("Operator sightline")));

  const nearTrap = setup("dash", "B Site", 0.81, 0.2);
  const trapResult = detectCollisions([nearTrap], { utilitySetups: [trap], sightlines: [], anchors: [], tellCards: [] });
  assert.equal(trapResult.items[0].status, "red");
  assert.ok(trapResult.items[0].reasons.some((reason) => reason.includes("trap placement proxy")));

  const nearAnchor = setup("dash", "A Site", 0.9, 0.9);
  const anchorResult = detectCollisions([nearAnchor], { utilitySetups: [], sightlines: [], anchors: [anchor], tellCards: [] });
  assert.equal(anchorResult.items[0].status, "red");
  assert.ok(anchorResult.items[0].reasons.some((reason) => reason.includes("Operator anchor")));
});

test("flags matching TELL- callouts and low-presence lanes green", () => {
  const setups = [setup("smoke", "A Site", 0.5, 0.2), setup("dash", "C Site", 0.05, 0.95)];
  const result = detectCollisions(setups, {
    utilitySetups: [],
    sightlines: [],
    anchors: [anchor],
    tellCards: [tellCard("Cypher Trapwire @ A Site")],
  });

  assert.equal(result.greenCount, 2);
  const tellExploit = result.items.find((item) => item.setup.callout === "A Site");
  const lowPresenceExploit = result.items.find((item) => item.setup.callout === "C Site");
  assert.equal(tellExploit?.status, "green");
  assert.ok(tellExploit?.reasons.some((reason) => reason.includes("TELL-")));
  assert.ok(lowPresenceExploit?.reasons.some((reason) => reason.includes("Low defensive presence")));
});

test("limits attack overlay to the most-used non-Sentinel setups", () => {
  const result = detectCollisions(
    [
      setup("low", "A", 0.1, 0.1, 2),
      setup("trapwire", "B", 0.2, 0.2, 20, true),
      setup("top", "C", 0.3, 0.3, 9),
      setup("spycam", "D", 0.7, 0.7, 7, true),
    ],
    { utilitySetups: [], sightlines: [], anchors: [], tellCards: [] },
    { topN: 2 }
  );

  assert.equal(result.items.length, 2);
  assert.equal(result.items[0].setup.ability, "top");
  assert.equal(result.items[1].setup.ability, "spycam");
});