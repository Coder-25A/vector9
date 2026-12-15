import type { TellCard } from "./types";

export type TellMetricMode = "frequency" | "winRate";

export interface TellMetricPresentation {
  label: string;
  value: string;
  detail: string;
}

export function formatTellPercentage(value: number | null): string {
  return value !== null && Number.isFinite(value) && value >= 0 && value <= 1
    ? `${Math.round(value * 100)}%`
    : "—";
}

export function formatTellMetric(card: TellCard, mode: TellMetricMode): TellMetricPresentation {
  if (mode === "winRate") {
    return {
      label: "Round win rate when used",
      value: formatTellPercentage(card.winRate),
      detail: card.winRate === null ? "No setup rounds observed" : "Observed on rounds with this setup",
    };
  }

  return {
    label: "Frequency",
    value: formatTellPercentage(card.rate),
    detail: `95% CI ${formatTellPercentage(card.wilsonLow)}–${formatTellPercentage(card.wilsonHigh)}`,
  };
}