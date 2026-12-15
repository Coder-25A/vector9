export interface MapSummary {
  map: string;
  displayName: string;
  matches: number;
}

export interface TeamIndexEntry {
  teamId: string;
  name: string;
  isHistoricalCloud9: boolean;
  maps: MapSummary[];
  totalRounds: number;
}

export interface IndexPayload {
  generatedAtUtc: string;
  seriesProcessed: number;
  teamsCount: number;
  qualityReport: Record<string, number>;
  teams: TeamIndexEntry[];
}

export interface TellCard {
  title: string;
  tag: "TELL+" | "TELL-" | "Top Observed Habit";
  lowSampleFallback: boolean;
  rate: number;
  rounds: number;
  totalRounds: number;
  matches: number;
  wilsonLow: number;
  wilsonHigh: number;
  winRate: number | null;
  baselineRate: number | null;
  baselineWinRate: number | null;
  baselineRounds: number;
  baselineCircuit: string | null;
  confidence: "High" | "Medium" | "Low";
  evidence: string;
  linkedSetup: string | null;
  falsifiability: string;
}

export interface UtilitySetup {
  agent: string;
  ability: string;
  callout: string;
  isSentinel: boolean;
  evidence: string;
  rounds: number;
  totalRounds: number;
  matches: number;
  rate: number;
  wilsonLow: number;
  wilsonHigh: number;
  winRate: number;
  confidence: "High" | "Medium" | "Low";
  u: number;
  v: number;
  topPhase: string;
  z?: number;
  floorLayer?: "Ground" | "Mid" | "High";
}

export interface LinkedSetup {
  agent: string;
  ability: string;
  trapCallout: string;
  opCallout: string;
  k: number;
  n: number;
  matches: number;
  rate: number;
  confidence: "High" | "Medium" | "Low";
}

export interface OpAnchor {
  callout: string;
  rounds: number;
  matches: number;
  winRate: number;
  u: number;
  v: number;
  topPlayer: string;
  evidence: string;
}

export interface Sightline {
  weapon: string;
  player: string;
  agent: string;
  ku: number;
  kv: number;
  vu: number;
  vv: number;
  window: string;
}

export interface SideData {
  rounds: number;
  matches: number;
  adaptation: {
    label: string;
    repeatAfterLossRate: number | null;
    sample: number;
  };
  tellCards: TellCard[];
  utilitySetups: UtilitySetup[];
  linkedSetups: LinkedSetup[];
  operator: {
    eligibleRounds: number;
    heldRounds: number;
    presenceRate: number;
    postEcoOpRate: number | null;
    postEcoSample: number;
    nonEcoOpRate: number | null;
    odinEligibleRounds: number;
    odinHeldRounds: number;
    anchors: OpAnchor[];
    killWindows: Record<string, number>;
    sightlines: Sightline[];
  };
}

export interface MapData {
  map: string;
  displayName: string;
  minimapPath: string;
  matches: number;
  precision5HzPct: number;
  floorRefZ?: number;
  sides: Partial<Record<"defender" | "attacker", SideData>>;
}

export interface TeamPayload {
  teamId: string;
  name: string;
  isHistoricalCloud9: boolean;
  maps: Record<string, MapData>;
}
