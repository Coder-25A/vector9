import type { UtilitySetup } from "./types";

export type FloorFilter = "All" | "Ground" | "Mid" | "High";

export function filterByFloor(setups: UtilitySetup[], filter: FloorFilter): UtilitySetup[] {
  if (filter === "All") return setups;
  return setups.filter((setup) => setup.floorLayer === filter);
}