# Junie & JetBrains Air Project Guidelines — Vector9

Follow `AGENTS.md` and `PLAN.md` in the repository root on every task.

## Non-Negotiable Rules
1. Never read, copy, decompress, or commit files from `../stl-hackathon-2026-grid-starter` into this repo.
2. All unit tests (`pipeline/tests/` and `web/src/domain/`) must use **synthetic fixtures only** — never excerpts of real GRID events.
3. Keep `web/src/domain/` pure TypeScript (no React/DOM/fetch imports).
4. Never add a chatbot UI or prompt input to `web/`.
5. Before finishing any task, run:
   - `python scripts/check_no_data.py`
   - `npm run typecheck` (inside `web/`)
   - `pytest` (when Python code changes)
