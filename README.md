# Vector9 — Visual-First VALORANT & Game Changers Tactical Scouting

**Cloud9 x JetBrains: Sky's The Limit Hackathon 2026 — Category 1 (VALORANT Tactical Scouting, Utility Placement & Operator Profiler) + Best AI-Powered Workflow Story**

Vector9 converts official GRID VALORANT & Game Changers telemetry (`817` valid series, `1,983` valid games across `13` competitive maps) into a 10-second visual pre-match scouting workbench for VCT Americas, Game Changers, and open-circuit coaches — with **zero chatbot UI**, **zero login**, and **zero Python setup** required for judges.

*(Cloud9 and Cloud9 GC are included as built-in historical benchmark and self-scout datasets alongside active VCT Americas & Game Changers rosters.)*

## Live Demo & Links
- **Live Hosted App (Vercel):** [https://jetbrains-b5g4wt8u9-builders-d33f.vercel.app/](https://jetbrains-b5g4wt8u9-builders-d33f.vercel.app/) *(available through the Feb 3, 2027 judging period)*
- **Demo Video (YouTube, `<= 2:45`):** *To be linked upon final Devpost submission*
- **Judge Quickstart:** [`JUDGES.md`](JUDGES.md)
- **Metrics & Formulas:** [`METRICS.md`](METRICS.md)
- **Data & License Policy:** [DATA\_POLICY.md](https://www.google.com/search?q=DATA_POLICY.md)
- **AI Workflow Story (Bonus Track):** [AI\_SHOWCASE.md](https://www.google.com/search?q=AI_SHOWCASE.md)

## Key Capabilities
1. **65/35 Visual-First Minimap Workbench:** HiDPI `1024x1024` official `valorant-api.com` minimaps (cached locally, never fetched at runtime), named callouts, and `All | Ground | Mid | High` 3D elevation filtering.
2. **Linked Setup Co-Occurrence:** Connects Sentinel placeables to Operator buy-end anchors within the same round (e.g., *"When Killjoy deploys Alarmbot @ B Site, Operator holds A Site in 40% of rounds"*).
3. **Leave-One-Out Circuit Baselines (`TELL+` / `TELL-`) + Frequency-vs-Win-Rate Flip:** Separates VCT Americas and Game Changers baselines (excluding each team from its own baseline), displays 95% Wilson confidence intervals, sample sizes (`n`, distinct matches), confidence badges, and an anti-strat falsifiability line on every Tell Card.
4. **After-Loss Adaptation (`Stubborn` vs. `Reactive`):** Measures whether a team repeats or changes its Sentinel setup immediately after losing a round.
5. **Attack vs. Defense Tactical Collision Mode:** Overlays an attacking team's top lanes onto a defending team's traps and Operator sightlines to flag **Red Collisions** and **Green Exploits**.
6. **Interactive Click-to-Counter Smoke Pin & Print Brief:** Click anywhere on the minimap to test a `450 cm` counter-smoke against real Operator kill sightlines (2D line-segment-to-circle geometry, explicitly labeled without wall-occlusion mesh) and export a clean print-ready brief via `window.print()`.

## JetBrains Tools Used
- **PyCharm Professional** (`.idea/` project configuration and Run Configurations)
- **JetBrains Air & Junie** (`.junie/guidelines.md`, multi-model routing across Junie Lite/Eco Mode and Claude via JetBrains AI Ultimate, documented with real session receipts and screenshots in [AI\_SHOWCASE.md](https://www.google.com/search?q=AI_SHOWCASE.md))

## Local Reproduction (From Official GRID Starter Data)

### Prerequisites
- Python `3.11+` (`3.14+` uses built-in `compression.zstd`; earlier versions install `zstandard`)
- Node.js `18+` and `npm`
- Official GRID starter dataset cloned **outside** this repository as a sibling folder (`STL_DATA_DIR`)

### Setup & Run
```bash
# 1. Sparse-clone official GRID VALORANT data outside this repo
git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../stl-hackathon-2026-grid-starter
cd ../stl-hackathon-2026-grid-starter
git sparse-checkout set meta val val-ability-supplements
cd ../vector9

# 2. (Optional) Install fast JSON parser & pytest
pip install orjson pytest

# 3. Cache official maps & agents locally (already committed in web/public/maps/ & config/)
python pipeline/fetch_val_api.py

# 4. Run streaming ETL (use --limit-series 10 for a ~15s sample run, or --top-teams 10 for full 817-series baselines)
python pipeline/build_mvp_data.py --limit-series 10
python pipeline/validate_etl.py

# 5. Run web app locally
cd web
npm install
npm run typecheck && npm run lint && npm test
npm run dev
```

### Verification Commands
```bash
python -m pytest pipeline/tests
python scripts/check_no_data.py
```

## License & Attribution
- **Original Code License:** MIT License ([LICENSE](https://www.google.com/search?q=LICENSE)). The MIT License applies **solely to Vector9's original source code** and does not grant rights to GRID data or third-party assets.
- **GRID & Third-Party Attribution:** Match data is provided by GRID. GRID event feeds are © GRID eSports GmbH and Riot Games, Inc.; supplements/indexes/metadata are © 2026 Cloud9 Esports, Inc. VALORANT is a trademark of Riot Games, Inc. Map and agent visual metadata are sourced from `valorant-api.com`. Independent hackathon project — not endorsed by Cloud9, JetBrains, or Riot Games.
