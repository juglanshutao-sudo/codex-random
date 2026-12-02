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

## V3 · Counterfactual decision forks

**Goal.** Let the player identify which harvest and council seats would have changed under a different earlier order, and continue the altered path if a work can no longer be funded.

**Change.** Added an immutable comparison over the existing seed and recorded later works. The result includes the last comparable week if an order is unaffordable, plus paired resource totals, harvest, pending salt and ballots. Previewing never mutates the saved game. Adopting a fork requires a separate confirmation. The adopted record remains an ordinary exportable save. The guide now names the comparison, and the modal has a programmatic title.

**Commands and observations.** Nine tests passed with `node tests/engine.test.js`, including three counterfactual boundary cases. `python tests/forks.py` used Chromium 156.0.8078.79. On the six-week winning sample, substituting first-week irrigation increased final grain from 5 to 12, reduced coin from 7 to 3 and lost the salt guild's final vote. The desktop run changed the selection by keyboard, verified retained focus, inspected the changed seat, canceled adoption, then adopted and reopened the losing ending. On a 360×780 touch viewport a different record ran out of funds before week 4. The player adopted its three-week prefix, drew salt and reopened week 5. A previously cashless week correctly exposed its only feasible work. [Rules output](../evidence/v3-tests.txt) and [browser output](../evidence/v3-browser.json).

**Visual inspection.** Opened the actual [desktop fork](../evidence/fork-desktop.png) and [small-screen funding cutoff](../evidence/fork-mobile.png) captures. The counters and column labels fit, the desktop keyboard focus ring is visible, and phone selects stack. The dialog scrolls vertically to reveal later records and the adoption controls. The browser measurements confirmed no horizontal scrolling in the document or dialog.

**Limit.** The counterfactual changes exactly one order and attempts the original suffix. To choose a new suffix, continue an interrupted path or start a new season. Cross-browser and assistive-technology user testing remain outside the evidence.

## V2 independent review correction

The reviewer imported a nested array containing a valid order name. JavaScript property lookup treated the array as a string, then rule resolution missed its effects. Replay and alternate-history operations now require a primitive action ID before lookup, with a regression at each entry point.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `7c0bdecb5e096a6a5f9719673299e6365385ebcb`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
