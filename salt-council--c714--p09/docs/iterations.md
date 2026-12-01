# Iteration ledger

## V0 · December 1, 2026 · finite decision spike

**Goal.** Check whether a six-week economy with a delayed salt cost, two-week ballots and variable weather can produce divergent endings. The stopping rule and seed checks were written in [the design note](design.md) before enumeration.

**Change.** Build a pure deterministic resolver with bounds, affordability, queued salinity, inundation, forecast, vote thresholds, six-week endings and replay.

**Command.** `node tests/balance.js > evidence/v0-balance.jsonl`. The six named seeds each admitted 585 affordable complete sequences. On KESTREL the counts were 28 empty granaries, 68 broken charters, 100 salt accords, 240 green inheritances and 149 shore keepers. Every tested seed had winning and losing sequences. [Raw counts and witness paths](../evidence/v0-balance.jsonl).

**Remaining.** Exhaustive over actions for the six named seeds only. The balance spike does not measure engagement or difficulty for players.

## V1 · December 1, 2026 · playable atlas

**Goal.** Complete the choose–settle–vote loop, readable weekly forecast, game end, browser persistence and portable replay.

**Change.** Ship the original basin illustration, keyboard-selectable map/orders, true one-step projection, guide, status indicators, new seed/retry, import/export and week-by-week ledger. Each model decision and report can be regenerated solely from the seed and action sequence. Research and asset provenance appear in [source notes](references.md).

**Commands and raw evidence.** `node tests/engine.test.js` passed six rule tests. `python tests/browser.py` exercised Chromium 156.0.8078.79 at 1440×980 and 390×844 with touch. It played the winning and losing KESTREL sequences, reopened the finished game, downloaded and restored the actual JSON, stepped through replay, and saved/reloaded an order on mobile. The initial browser test matched untransformed mixed-case text against the visibly uppercase replay metadata. Changing that assertion to a case-insensitive content check allowed the complete flow to run. [Rule test output](../evidence/v1-tests.txt), [browser output](../evidence/v1-browser.json), [downloaded sample](../demo/green-inheritance.json), [reconstructed run](../demo/season-report.txt).

**Visual self-check.** Opened the actual [desktop](../evidence/desktop.png), [mobile](../evidence/mobile.png) and [ending](../evidence/ending.png) captures. All three sites and orders are legible, keyboard focus is available, status survives reload, and the mobile document stays within its viewport. The full-page mobile capture shows that issuing an order on 390×844 requires a short scroll. No motion is used. Independent review is coordinated separately.

**Remaining.** Native-language UI is English. The game models fictional ordinal soil and water conditions. Only Chromium was exercised. On small screens the action consequence is below the fold after the turn, and two candidate futures currently require separate playthroughs to compare.
