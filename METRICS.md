# METRICS.md — Definitions, Formulas & Honesty Caveats

Every metric in Vector9 is computed deterministically from official GRID VALORANT event feeds (`val/events_*_grid.jsonl.zst`), `val-ability-supplements/`, and `meta/*.csv` — with zero LLM-generated statistics.

## 1. Data Hygiene & Observation Units
- **Valid Series & Rollback Filtering:** Only games with `session_valid == true` in `meta/games.csv` are included. Events are buffered per `(session, game_id)` and discarded if a `series-!started-game` rollback occurs. Known merged-map series (`2890334`, `2890361`) are excluded.
- **Undone Abilities:** `player-!used-ability` events remove the matching prior cast in the same round so recalled buy-phase setups are not double-counted.
- **Round-Counted Frequencies:** Utility frequencies count **distinct rounds** containing `(agent, ability, callout)` divided by total valid rounds played on that `(team, map, side)` — never raw multi-cast spam.
- **Observation Unit & Breadth:** Every percentage displays `rounds / totalRounds` (`k/N`), distinct `matches`, and a confidence badge (`High`: `n >= 15` and `matches >= 3`; `Medium`: `n >= 8` and `matches >= 2`; `Low`: otherwise).

## 2. Coordinate Projection & 3D Elevation
- **Swapped-Axis Transform (`1024x1024` minimap, top-left origin):**
  - `u = game_y * xMultiplier + xScalarToAdd`
  - `v = game_x * yMultiplier + yScalarToAdd`
  - `yMultiplier` is negative in `valorant-api.com`, so no secondary Y-axis inversion is applied.
- **Ability Supplement Quality Handling (`val-ability-supplements/README.md`):**
  - `ok` and `missing_after`: use `interpolated.position`.
  - `gap_exceeded`: do not use `interpolated`; snap to whichever of `frame_before` or `frame_after` has the smaller `|offset_ms|` within tolerance (`500 ms` for 5 Hz; `1200 ms` for 1 Hz VCT Americas 2025).
  - **5 Hz Precision Share:** Auto-detected per cast via `frame_after.offset_ms - frame_before.offset_ms < 700 ms`.
- **3D Floor Layer (`Ground | Mid | High`):** Computed deterministically per map relative to the map's 10th-percentile cast height (`FLOOR_REF_PERCENTILE = 0.10`, `FLOOR_MID_DZ = 150.0`, `FLOOR_HIGH_DZ = 450.0` in `pipeline/build_mvp_data.py`):
  - `Ground`: `z - floor_z < 150 cm`
  - `Mid`: `150 cm <= z - floor_z < 450 cm`
  - `High`: `z - floor_z >= 450 cm`

## 3. Evidence Honesty Labels
GRID ability supplements record the **caster's** 3D position at cast time, not where projectiles land. Vector9 enforces strict labels everywhere:
- **`Placement Proxy (Deploy Pos)`:** Short-range Sentinel placeables (`trapwire`, `spycam`, `turret`, `alarmbot`, `trademark`, `rendezvous`, `shear`, `arc-rose`, `sonic-sensor`, `interceptor`, `crosscut`, `barrier-orb`) deployed directly near the caster.
- **`Cast Origin (Map Smoke)`:** Global map-placed smokes (`dark-cover`, `sky-smoke`, `ruse`, `nebula`, `nebula-dissipate`, `stars`) — never interpreted as smoke landing locations.
- **`Cast Origin`:** All other thrown or directional abilities.
- **`Buy-End Anchor`:** Observed player `(x, y)` at `round-ended-freezetime` while holding an Operator.

## 4. Core Tactical Metrics
- **95% Wilson Score Confidence Interval (`z = 1.96`):** Computed on `(k, n)` for every Tell Card rate so small samples cannot masquerade as certainties.
- **Leave-One-Out Circuit Baselines (`TELL+` / `TELL-`):** Computed separately for **VCT Americas** and **Game Changers**, always excluding the target team's own rounds from its peer baseline (`card_classification` in `pipeline/build_mvp_data.py`):
  - `TELL+`: `rounds >= 5`, distinct setup `matches >= 3`, `baseline_rounds >= 20`, and `wilson_low > baseline_rate`.
  - `TELL-`: slice `total_rounds >= 5`, slice `matches >= 3`, `agent_played == true`, `baseline_rounds >= 20`, `baseline_rate >= 0.20`, and `wilson_high < baseline_rate`.
  - Slices not meeting either threshold fall back cleanly to **`Top Observed Habit`** so no map renders an empty screen.
- **Linked Setup Co-Occurrence:** Within the same `(game_id, round, team_id, side)`, links each Sentinel `(agent, ability, trapCallout)` with the team's `Buy-End Anchor` Operator callout (`k / n` rounds where both occurred, requiring `n >= 2` and `k >= 2`).
- **After-Loss Adaptation (`Stubborn` vs. `Reactive`):** Share of rounds immediately following a **lost** round where the team repeats at least one `(agent, ability, callout)` Sentinel setup (`>= 60%` = `Stubborn`, `<= 35%` = `Reactive`, `36–59%` = `Balanced`, `< 3` samples = `Low Sample`).
- **Operator & Odin Eligibility:** At `round-ended-freezetime`, `money` is post-buy balance; a round is eligible if a player holds the weapon OR `money + loadoutValue >= 4700` (Operator) / `3200` (Odin). **Post-Eco Op Rate** isolates eligible rounds immediately following a round where team average `loadoutValue < 1500`.
- **Click-to-Counter Smoke Pin (`counterSim.ts`):** Uses 2D **point-to-line-segment distance** (`r = 0.036` normalized UV ≈ `450 cm` smoke radius) against observed Operator killer→victim sightlines. Explicitly labeled *"2D sightline geometry — no wall-occlusion mesh"*.
