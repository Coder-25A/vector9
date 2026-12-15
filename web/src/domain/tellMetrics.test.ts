import assert from "node:assert/strict";
import test from "node:test";
import { formatTellMetric } from "./tellMetrics.ts";
import type { TellCard } from "./types";

const syntheticCard: TellCard = {
  title: "Synthetic Cypher Trap",
  tag: "Top Observed Habit",
  lowSampleFallback: false,
  rate: 0.375,
  rounds: 3,
  totalRounds: 8,
  matches: 3,
  wilsonLow: 0.14,
  wilsonHigh: 0.69,
  winRate: 0.6667,
  baselineRate: 0.2,
  baselineWinRate: 0.55,
  baselineRounds: 24,
  baselineCircuit: "VCT Americas",
  confidence: "Low",
  evidence: "Placement Proxy (Deploy Pos)",
  linkedSetup: null,
  falsifiability: "Synthetic fixture",
};

test("formats frequency with its Wilson interval", () => {
  assert.deepEqual(formatTellMetric(syntheticCard, "frequency"), {
    label: "Frequency",
    value: "38%",
    detail: "95% CI 14%–69%",
  });
});

test("formats win rate separately from setup frequency", () => {
  assert.deepEqual(formatTellMetric(syntheticCard, "winRate"), {
    label: "Round win rate when used",
    value: "67%",
    detail: "Observed on rounds with this setup",
  });
});

test("shows an em dash rather than NaN for missing or invalid values", () => {
  assert.equal(formatTellMetric({ ...syntheticCard, winRate: null }, "winRate").value, "—");
  assert.equal(formatTellMetric({ ...syntheticCard, rate: Number.NaN }, "frequency").value, "—");
});