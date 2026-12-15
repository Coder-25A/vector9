# AGENTS.md — Operating Contract for Vector9

This repository is **Vector9**, a Category 1 (VALORANT / Game Changers) entry for the **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**. All coding agents (JetBrains Air, Junie, Claude, Codex, Gemini CLI) MUST follow these rules on every task.

---

## 1. Data & License Compliance (NEVER VIOLATE)
1. **External Data Only:** `stl-hackathon-2026-grid-starter` MUST remain in sibling directory `STL_DATA_DIR` (`../stl-hackathon-2026-grid-starter`). Never copy, move, or commit it.
2. **Banned Files:** Never commit `*.zst`, `*.jsonl`, `*.parquet`, `*.sqlite`, `*.duckdb`, `*.zip`, `*.tar.gz`, `/meta/`, `/val/`, `/lol/`, `/val-ability-supplements/`, `/web/public/data/`, or any file `> 2 MB`.
3. **Deployment Model:** Keep `web/public/data/` git-ignored so the public MIT repo contains code and synthetic test fixtures only. Deploy compact, non-reconstructable aggregates via `vercel deploy --prebuilt`.
4. **No Individual Profiling (§3(e)):** Display **in-game handles and team-level tendencies only**. Never join external player data.
5. **No Secrets:** Zero API keys, zero login, zero private backend calls in `web/`.
6. **JetBrains Proof:** Keep `.idea/`, `.junie/`, and `.run/` tracked (excluding personal state like `.idea/workspace.xml`).
7. **Attribution:** Preserve the GRID / Cloud9 / Riot / JetBrains attribution and independent-entry disclaimer in `README.md` and `web/src/app/page.tsx`.

---

## 2. Truth Hierarchy & Cloud-Model Data Policy
- **Data Beats Docs:** Real GRID data and official docs override `PLAN.md` and this file. If real data contradicts a documented assumption, stop, report it, and update `PLAN.md` / `METRICS.md`.
- **Cloud-Model Safety (§4(c)):** Inspect schema, field names, and tiny samples only. Never paste large raw GRID event dumps into prompts, chat, or logs.

---

## 3. Scope & Engineering Standards
- **Scope Lock:** Build only what the current phase in `PLAN.md` lists. Feature freeze is **Jan 3, 2027**. Ask before adding new dependencies or pages.
- **Cross-Platform Python:** Use `python` / `pathlib`, `compression.zstd` (Python 3.14+) with `zstandard` fallback, and never decompress `.zst` archives to disk. Support `--limit-series N` on ETL scripts.
- **Pure Domain Math:** Keep `web/src/domain/` free of React, DOM, and network calls so unit tests run fast.
- **Evidence Honesty:** Label `val-ability-supplements` cast positions accurately (`Placement Proxy (Deploy Pos)` / `Cast Origin`), never as confirmed trap landings. Label Click-to-Counter as *"2D sightline geometry — no wall-occlusion mesh"*.
- **UI Budget:** Zero chatbot/prompt box. Max 3 Tell Cards visible. Always display `n`, matches, confidence badge, and handle `n == 0` without `NaN`/`Infinity`.

---

## 4. Verification Gates & AI Workflow Logging
- **Fast Gate (Every Task):**
  - `python scripts/check_no_data.py` exits `0` and `git diff --cached --name-only` is clean.
  - `pytest pipeline/tests` exits `0` (synthetic fixtures only — never real GRID excerpts).
  - In `web/`: `npm run typecheck`, `npm run lint`, and `npm test` exit `0`.
- **Slow Gate (ETL Changes Only):** Run `python pipeline/build_mvp_data.py --limit-series 10` (full run at milestones only).
- **AI Workflow Logging:** After each meaningful milestone or bug fix, append a short factual entry to `AI_SHOWCASE.md` (what was asked, what failed, how you verified it, and which JetBrains tool was used).
