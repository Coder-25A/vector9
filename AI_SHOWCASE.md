# AI Workflow Notes

## 2026-12-15 — Evidence wording and unit tests

- Asked: Rename Sentinel cast-position evidence to `Placement Proxy (Deploy Pos)` and add synthetic-only Python and TypeScript unit tests.
- Failed: The regression test reproduced the old `Confirmed Placement` label; the first Node run also exposed CommonJS module detection, and a geometry assertion had an incorrect expected value. A scoped ESM marker and corrected synthetic expectations resolved these test issues.
- Verified: `python -m pytest pipeline/tests` passed (5 tests), `npm run typecheck` passed, `npm test` passed (3 tests), and `python scripts/check_no_data.py` passed. `npm run lint` could not run non-interactively because Next.js prompted to configure ESLint.
- Tool: Junie.

## 2026-12-15 — ETL validation and circuit baselines

- Asked: Add five ETL validation gates, circuit-specific leave-one-out baselines and Tell Card tags, and a Frequency-vs-Win-Rate toggle.
- Failed: The first direct validator run hit a package-import error and the oversized-payload fixture contained invalid JSON; both were corrected. ESLint's initial interactive setup and hook-order findings were resolved with a flat config and behavior-preserving component updates.
- Verified: `python -m pytest pipeline/tests` passed (14 tests; one third-party deprecation warning); `npm run typecheck`, `npm run lint`, and `npm test` passed (6 tests). `python pipeline/build_mvp_data.py --limit-series 10` completed in 12.3s (3.2 KB index, 61.1 KB baselines); all five `python pipeline/validate_etl.py` gates and `python scripts/check_no_data.py` passed; `git diff --cached --name-only` was empty.
- Tool: Junie.

## 2026-12-15 — Elevation floors and attack/defense collisions

- Asked: Add deterministic map-relative Ground/Mid/High tags, a compact floor filter, and a Scout/Attack-vs-Defense collision mode with synthetic tests.
- Failed: Initial lint flagged synchronous attacker-state updates in an effect, Node needed an explicit `.ts` geometry import, and the first collision assertion assumed input order; the state selection was derived, import fixed, and test now locates results by callout.
- Verified: `python -m pytest pipeline/tests` passed (17 tests; one third-party pytest deprecation warning); in `web/`, `npm run typecheck` and `npm run lint` passed, and `npm test` passed (11 tests). `python scripts/check_no_data.py` passed (0 tracked/staged files); `python pipeline/validate_etl.py --limit-series 10` completed in 18.2s with all five gates passing (7 map references, 12 payload size checks); `git diff --cached --name-only` was empty.
- Tool: Junie.