# Vector9 — Master Execution Plan

**Hackathon:** Cloud9 x JetBrains: Sky's The Limit Hackathon 2026  
**Track:** Category 1 (VALORANT / Game Changers) — Tactical Utility Placement & Operator/Odin Profiler  
**Bonus Track:** Best AI-Powered Workflow Story (documented in `AI_SHOWCASE.md` via PyCharm + JetBrains Air / Junie)  
**Hard Submission Deadline:** Wednesday, Jan 13, 2027 @ 12:30 AM IST (Jan 12, 2027 @ 11:00 AM PT)  
**Judging Period:** Jan 27 – Feb 3, 2027 @ 3:00 PM PT (Winners ~Feb 8, 2027)

---

## 1. Product Vision & Positioning

**Primary Users:** Professional VALORANT & Game Changers coaches and VCT Americas / open-circuit analysts seeking fast, evidence-backed pre-match scouting.  
*(Note: Following Cloud9's Dec 4, 2026 competitive VALORANT exit, Cloud9 and Cloud9 GC are featured as built-in historical benchmark & self-scout datasets rather than assuming an active VCT Americas roster.)*

**One-liner:** *Vector9 turns official GRID VALORANT & Game Changers series into a 10-second visual pre-match gameplan — linking Sentinel utility setups to Operator holds, exposing Stubborn vs. Reactive after-loss habits, and testing counter-smokes directly on the official minimap.*

### Visual-First Design Mandate
- **Zero chatbot UI:** Every insight is visual on an official minimap, never behind a prompt box.
- **65 / 35 Layout:** Left **65%** is a HiDPI `1024x1024` official minimap with interactive Click-to-Counter Smoke Pin; right **35%** is max **3 Tell Cards** + **Operator & Odin Profiler**.
- **Hosted & Instant:** Deployed on Vercel using compact, non-reconstructable per-team aggregate JSON (`web/public/data/`, git-ignored via `vercel deploy --prebuilt`). Zero login, zero API keys, zero Python setup for judges.

---

## 2. Compliance & Data Licensing (`LICENSE.md`)

- **Raw Data Isolation:** `stl-hackathon-2026-grid-starter` stays in sibling directory `STL_DATA_DIR` (`../stl-hackathon-2026-grid-starter`), never inside `vector9/`.
- **MIT Code Only:** The root MIT `LICENSE` applies strictly to Vector9's original source code — never to GRID data or Riot/Cloud9 assets.
- **Public Aggregates (§4(b)):** Live demo serves compact, non-reconstructable team-level aggregates (`index.json` ~13.5 KB, per-team JSON ~174–290 KB) with **in-game handles and team tendencies only** (§3(e)).
- **Post-Judging Shutdown (§6):** Switch live deployment to synthetic demo mode once the judging period ends (Feb 3, 2027).
- **Required Attribution (README & Footer):**  
  *"Match data is provided by GRID. GRID event feeds are © GRID eSports GmbH and Riot Games, Inc.; supplements/indexes/metadata are © 2026 Cloud9 Esports, Inc. VALORANT is a trademark of Riot Games, Inc. Independent hackathon project — not endorsed by Cloud9, JetBrains, or Riot Games."*

---

## 3. Scope: MVP (Shipped Day 1) → Ordered Stretch → Cut

### MVP (Complete & Live Locally — Dec 15)
- [x] Day-1 Spike verified on live GRID bytes (`817` valid series, `1,983` valid games, `13/13` maps matched, `30/30` in-bounds projection).
- [x] Curated 10-team streaming ETL (`278` valid series, zero empty teams, `check_no_data.py` clean).
- [x] HiDPI official minimap canvas (`13` competitive maps cached locally from `valorant-api.com`).
- [x] Callout-binned Sentinel & utility setups with **Linked Setup Co-Occurrence** (`Sentinel trap <-> Operator hold`).
- [x] Max 3 Tell Cards with `n`, matches, 95% Wilson CI, confidence badge, **After-Loss Adaptation (`Stubborn` / `Reactive`)**, and falsifiability line.
- [x] Operator & Odin Profiler (`Op Presence`, `Post-Eco Op`, `Odin`, top buy-end anchors, killer→victim sightlines).
- [x] Interactive **Click-to-Counter Smoke Pin** (`2D sightline geometry — no wall-occlusion mesh`) + `Print Brief`.

### Ordered Stretch List (Dec 16 – Jan 3, Only As Many As Fit)
1. **Evidence Honesty & Unit Tests:** Rename `Confirmed Placement` → `Placement Proxy (Deploy Pos)`, add `pipeline/tests/` + `web/src/domain/counterSim.test.ts` + `pipeline/validate_etl.py`.
2. **League-Baseline Noise Subtraction (`TELL+` / `TELL-`):** Separate VCT Americas vs. Game Changers baselines across all 817 valid series + Frequency-vs-Win-Rate flip.
3. **Team-vs-Team Tactical Collision Mode:** Overlay Attack lanes onto opponent Defense traps & Op sightlines (`Red Collisions` + `Green Exploits`).
4. **3D Floor Layer Filter (`Ground / Mid / High`)** + **Current Roster / Recent Patch Toggle**.

### Permanently Cut
- Possession-shift heuristics (teammate-drop / steal), Category 3 mini-game, whiteboard pen, custom PDF library, DBSCAN clustering.

---

## 4. Schedule & Milestones

| Dates | Milestone | Exit Criterion |
|---|---|---|
| **Dec 15–16** | Day-1 Spike + MVP Workbench | Local Next.js workbench live on 10 teams *(Done Dec 15)* |
| **Dec 17–23** | Unit tests, `validate_etl.py`, Vercel prebuilt deploy | Fast/slow gates green; live Vercel URL active |
| **Dec 24–Jan 3** | Ordered Stretch items 1–4 + UI polish | **Hard Feature Freeze Jan 3** |
| **Jan 4–7** | 3-match independent validation (`VALIDATION.md`, `METRICS.md`, `JUDGES.md`, `AI_SHOWCASE.md`), `<= 2:45` YouTube video | Video uploaded, Devpost draft ready |
| **Jan 8–10** | Fresh-clone reproducibility test, bug fixes only | **Submit Jan 10** (3-day buffer before Jan 13 @ 12:30 AM IST) |
