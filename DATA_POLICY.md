# DATA_POLICY.md — GRID Data Licensing, Privacy & Third-Party Assets

## 1. GRID License Compliance (`stl-hackathon-2026-grid-starter/LICENSE.md`)
- **Raw Data Isolation (§3(a)):** The official GRID starter repository (`stl-hackathon-2026-grid-starter`) is stored strictly outside this repository (`STL_DATA_DIR`). Root-anchored `.gitignore` rules and `scripts/check_no_data.py` block committing `.zst`, `.jsonl`, `.parquet`, `.sqlite`, `.duckdb`, `/meta/`, `/val/`, `/lol/`, `/val-ability-supplements/`, `/web/public/data/`, or any file `> 2 MB`.
- **MIT License Scope:** The root MIT `LICENSE` applies **only** to Vector9's original source code — never to GRID data or third-party assets.
- **Public Demo Aggregates (§4(b)):** The hosted Vercel demo is deployed directly via Vercel CLI (`vercel deploy --prod` from `web/`) while `web/public/data/` remains git-ignored, so zero GRID-derived files enter the public MIT Git repository. Served JSON files (`index.json`, `league_baselines.json`, `teams/<id>.json`) contain strictly compact, non-reconstructable team-level aggregate statistics — no raw event logs and no ability to reconstruct original GRID feeds.
- **No Individual Profiling (§3(e)):** Vector9 displays in-game handles and team-level tactical tendencies only. No external player identities, bios, or social profiles are joined.
- **End of Hackathon Period (§6):** The real-data demo remains accessible throughout the official judging period (**Jan 27 – Feb 3, 2027 @ 3:00 PM PT**). Upon conclusion of judging, the live site is switched to synthetic demo mode and GRID data use ceases.

## 2. AI Tool Privacy Verification (§4(c))
All coding agents operate under `AGENTS.md` and `.junie/guidelines.md`: no raw GRID event dumps are pasted into chat/prompts, and all automated unit tests use synthetic fixtures only.

| Tool Used | Purpose | Training / Retention Opt-Out Status | Verified Date |
|---|---|---|---|
| **PyCharm Professional + JetBrains Air / Junie** | Core IDE, ETL/UI development, automated tests | `Settings -> Appearance & Behavior -> System Settings -> Data Sharing -> Send detailed code-related data` verified **unchecked** (disabled by default on commercial / All Products Pack licenses; no model training on customer inputs). | `2026-12-15` |
| **Claude (via JetBrains AI Ultimate)** | ETL validation gates, baselines, Collision UI | Routed through JetBrains AI with Data Sharing unchecked (neither JetBrains nor third-party LLM providers train on customer inputs). | `2026-12-15` |

## 3. Third-Party Assets & Attribution
- **GRID / Cloud9 / Riot Notice:** Match data is provided by GRID. GRID event feeds are © GRID eSports GmbH and Riot Games, Inc.; supplements/indexes/metadata are © 2026 Cloud9 Esports, Inc. VALORANT is a trademark of Riot Games, Inc. Independent hackathon project — not endorsed by Cloud9, JetBrains, or Riot Games.
- **Map & Agent Visual Assets:** Top-down minimap PNGs and agent/callout metadata are snapshotted once at build time from the community [valorant-api.com](https://www.google.com/search?q=https%3A%2F%2Fvalorant-api.com%2F) API (`config/val_api_snapshot.json`, `web/public/maps/`).
- **Demo Video Audio:** Only original voiceover and/or royalty-free audio (no copyrighted music).
