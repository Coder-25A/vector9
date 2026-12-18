# JUDGES.md — 30-Second Quickstart & Verification Guide

## 1. Fastest Way to Test Vector9 (Zero Setup)
1. Open the live Vercel demo: **[https://jetbrains-b5g4wt8u9-builders-d33f.vercel.app/](https://jetbrains-b5g4wt8u9-builders-d33f.vercel.app/)**
2. **5-Second Glance:** The workbench opens directly on real pro data (zero login, zero chatbot).
   - Switch teams (`Cloud9`, `Cloud9 GC`, `Made In Brazil`, `Team Liquid Visa`, and 6 additional pro rosters) and played maps.
   - Toggle **Frequency vs. Win Rate** on the Tell Cards panel to see which habits actually win rounds.
   - Check the **After-Loss Adaptation** badge (`Stubborn` / `Reactive`) and **Linked Setup** callouts inside each card.
3. **Interactive Counter-Smoke Test:** Click anywhere on an Operator sightline (red line) on the minimap to drop a green dashed Counter-Smoke pin and inspect the % of observed Op duels denied.
4. **Collision Mode & 3D Floor Filter:** Switch the top-bar pill to **Attack vs. Defense Collision**, pick an attacking team, and toggle `All | Ground | Mid | High` above the minimap.
5. **Print Brief:** Click **Print Brief** for a clean coach-ready one-pager.

## 2. Mapping to the 5 Equally Weighted Judging Criteria
- **Technological Implementation:** Zero-decompression streaming ETL over `817` valid GRID series (optional `orjson` with stdlib JSON fallback + `ProcessPoolExecutor`), 5 automated ETL validation gates (`pipeline/validate_etl.py`), 17 Python + 11 TypeScript synthetic unit tests, built in **PyCharm Professional** with **JetBrains Air & Junie**.
- **Design:** Visual-first 65/35 minimap layout, HiDPI canvas, max 3 Tell Cards, zero `NaN`/empty states, print-ready CSS.
- **Potential Impact:** Solves pre-match utility & Operator scouting for VCT Americas and Game Changers coaches in seconds without requiring Python or SQL.
- **Quality of Idea:** Combines **Linked Setup Co-Occurrence** (Sentinel trap ↔ Operator hold), **Stubborn vs. Reactive** after-loss adaptation, **Attack vs. Defense Collision Mode**, leave-one-out circuit baselines (`TELL+`/`TELL-`), and an honest 2D Counter-Smoke simulator.
- **Presentation:** Live Vercel demo, `METRICS.md`, `DATA_POLICY.md`, and JetBrains Air/Junie session logs in `AI_SHOWCASE.md` *(YouTube walkthrough and session screenshots to be added prior to final Devpost submission)*.

## 3. Automated Verification Commands (Local)
```bash
python -m pytest pipeline/tests
python pipeline/validate_etl.py --limit-series 10
python scripts/check_no_data.py
cd web
npm run typecheck
npm run lint
npm test
```
