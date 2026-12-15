import { pointToSegmentDist } from "./counterSim.ts";
import type { OpAnchor, Sightline, TellCard, UtilitySetup } from "./types";

export interface CollisionDefense {
  utilitySetups: UtilitySetup[];
  sightlines: Sightline[];
  anchors: OpAnchor[];
  tellCards: TellCard[];
}

export interface CollisionOptions {
  topN?: number;
  sightlineRadius?: number;
  trapRadius?: number;
  anchorRadius?: number;
  presenceRadius?: number;
}

export interface CollisionItem {
  setup: UtilitySetup;
  status: "red" | "green" | "neutral";
  reasons: string[];
}

export interface CollisionResult {
  items: CollisionItem[];
  redCount: number;
  greenCount: number;
  neutralCount: number;
}

const normalized = (value: string) => value.toLowerCase().replace(/[^a-z0-9]/g, "");
const sentinelTrapAbilities = new Set(["alarmbot", "sonic-sensor", "trademark", "trapwire", "turret"]);

const isSentinelTrap = (setup: UtilitySetup) =>
  setup.isSentinel && sentinelTrapAbilities.has(setup.ability.toLowerCase());

function tellCardMatchesCallout(card: TellCard, callout: string): boolean {
  if (card.tag !== "TELL-") return false;
  const cardCallout = card.title.split("@").pop()?.trim();
  return Boolean(cardCallout && normalized(cardCallout) === normalized(callout));
}

export function detectCollisions(
  attackSetups: UtilitySetup[],
  defense: CollisionDefense,
  options: CollisionOptions = {}
): CollisionResult {
  const topN = Math.max(0, Math.floor(options.topN ?? 8));
  const sightlineRadius = options.sightlineRadius ?? 0.04;
  const trapRadius = options.trapRadius ?? 0.045;
  const anchorRadius = options.anchorRadius ?? 0.045;
  const presenceRadius = options.presenceRadius ?? 0.1;
  const attacks = attackSetups
    .filter((setup) => !isSentinelTrap(setup))
    .slice()
    .sort((a, b) => b.rounds - a.rounds || a.agent.localeCompare(b.agent) || a.ability.localeCompare(b.ability) || a.callout.localeCompare(b.callout))
    .slice(0, topN);

  const items = attacks.map((setup): CollisionItem => {
    const reasons: string[] = [];
    if (defense.sightlines.some((line) =>
      line.weapon === "operator" && pointToSegmentDist(setup.u, setup.v, line.ku, line.kv, line.vu, line.vv) <= sightlineRadius
    )) {
      reasons.push("Attack lane intersects an Operator sightline (2D geometry)");
    }
    if (defense.utilitySetups.some((trap) =>
      isSentinelTrap(trap) && Math.hypot(setup.u - trap.u, setup.v - trap.v) <= trapRadius
    )) {
      reasons.push("Attack lane is near a Sentinel trap placement proxy");
    }
    if (defense.anchors.some((anchor) => Math.hypot(setup.u - anchor.u, setup.v - anchor.v) <= anchorRadius)) {
      reasons.push("Attack lane is near an Operator anchor");
    }

    if (reasons.length > 0) return { setup, status: "red", reasons };

    if (defense.tellCards.some((card) => tellCardMatchesCallout(card, setup.callout))) {
      return { setup, status: "green", reasons: ["Defender TELL- marks this callout as a skipped default"] };
    }

    const nearbyUtility = defense.utilitySetups.some((utility) =>
      Math.hypot(setup.u - utility.u, setup.v - utility.v) <= presenceRadius
    );
    const nearbyAnchor = defense.anchors.some((anchor) =>
      Math.hypot(setup.u - anchor.u, setup.v - anchor.v) <= presenceRadius
    );
    if (!nearbyUtility && !nearbyAnchor) {
      return { setup, status: "green", reasons: ["Low defensive presence within the lane radius"] };
    }
    return { setup, status: "neutral", reasons: ["No nearby defensive collision or exploit signal"] };
  });

  return {
    items,
    redCount: items.filter((item) => item.status === "red").length,
    greenCount: items.filter((item) => item.status === "green").length,
    neutralCount: items.filter((item) => item.status === "neutral").length,
  };
}