# Development record

**V0 · evidence can change the decision.** Enumerated all 216 hidden completions in a three-die fixture. A matching inspection moved the chance of the claim holding from 16/216 to 91/216. The exact fixture and output are in `tests/v0.cjs` and `evidence/v0.txt`. This checks a mechanism, not perceived difficulty.

**V1 · playable match.** Built the deterministic engine, separate bot view, two policies, four actions, standing, score settlement, per-match seal budgets, local save and record import/export. Failure to load a malformed record leaves the live match intact. The ledger scrubs human decisions and shows all resulting bot events. See `node tests/engine.cjs` (400 complete matches) and `python tests/browser.py` (two independent Chromium contexts, one handset viewport). Seed `post` finished after 11 human decisions on both devices. The source and screenshots are ready for independent review. Strategic legibility after settlement remains a comparison target.
