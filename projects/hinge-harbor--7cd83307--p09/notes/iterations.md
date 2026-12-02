# Implementation record

## V0 · 0.1.0 · spike 0f5574862aac

**Question.** Can fixed-direction overlapping hinges support a graduated campaign with exact par? The success criterion was to find six distinct depths between the two board sizes and a legal depth-reducing move from every reachable non-goal layout. The stopping bound was exhaustive enumeration of at most 8! layouts per layout geometry.

**Change and result.** Ran the independent Python reverse-BFS probe on the alternating direction layouts. Six crates reach 120 of 720 permutations with maximum depth 9. Eight crates reach all 40,320 permutations with maximum depth 17. All visited non-goal permutations had a legal descending successor. See [complete depth distributions and hashes](../evidence/v0.json). This ruled out uniformly shuffling the six-crate permutations as a way of creating guaranteed-solvable puzzles.

**Remaining issue.** Graph depth does not establish player comprehension or enjoyment. We still needed an on-board control and an independently implemented shortest-route check.

## V1 · 1.0.0 · functional content 00c73aef558b

**Change.** Eight authored starts, five direction patterns beyond the initial configuration, budgets of 5–13, keyboard and touch input, affected-cell previews, a live target manifest, exact directional hints, editable history, validated browser saves and stepwise best-run replay. The first four levels use two hinges and the last four use three. A per-pattern distance table is built on the first hint request.

**Function check.** Node 24.22.3 verified all starts using an independent forward BFS with a separate literal four-cell permutation. Pars in campaign order were 2, 3, 4, 5, 4, 6, 8, 11. Malformed histories, illegal ports, continuations past a win, and an unreachable start are covered. The certificates record the specific letters and number of states popped before finding the target.

**Browser check.** Playwright 1.62.0 with Chromium 156.0.8078.79 opened the local HTTP entry, applied all eight certificates through keyboard events, reloaded in-progress and cleared states, replayed a best route both directions, and tested the turn cap, undo, restart and corrupted storage. A 390×844 touch viewport tapped two hinges to solve Pilot Wharf, then exercised a third hinge on Dry Dock with reduced motion. All hinge targets were at least 44 pixels across and the tested viewport had no horizontal overflow. Browser file navigation was blocked by the managed policy, so instructions use the tested local HTTP entry.

**Image check.** Opened the desktop, mobile and completion PNGs. A first capture exposed a missing hint glyph and an end-state capture during a rotation. Removed the optional glyph, made the pivot arrows vector geometry, and waited for animation completion before capturing the winning board. Reopened all three images and confirmed the last board displays 1–8 in order. The screenshot and gameplay checks are implementation self-review.

**Remaining issue.** The campaign was tested in desktop Chromium and Chromium mobile emulation. Real-device ergonomics, Safari/Firefox storage behavior and a human difficulty ranking remain unmeasured.

The V0 identity is the SHA-256 prefix of tests/spike.py. V1 functional identity is the prefix of `sha256sum index.html src/* tests/* | sha256sum` from the project directory before later revisions.

## V2 · 1.1.0 · review repairs

**Goal.** Reproduce P15's cross-tab data loss and missing-best recovery cases on frozen V1 8d1d831. Running the reviewer's Chromium scenario reproduced Salt Steps returning to turn 0 after a different tab undid a move in Pilot Wharf, and a completed legacy save with no replay.

**Change.** Each berth now owns an independent current run. Each winning length has its own best-run slot; a slower win cannot overwrite a faster one. Each tab remembers its selected berth across refresh while a fresh tab starts at the last selected berth. Valid legacy runs migrate; a solved run can rebuild its missing best. Storage events synchronize the displayed berth. Enlarged arrowheads and added CW/CCW labels.

**Check.** Replayed the requested two-tab sequence, reloaded both, entered the recovered best replay, stepped forward and restored the solved board. All eight independent par certificates and browser tests passed. See [review cases](../evidence/v2-recheck.json) and [V2 source hashes](../evidence/v2-source.sha256). The regression run caught a new tab failing to remember its first berth on refresh; recording the initial tab selection fixed it before the V2 freeze.

**Remaining issue.** Multiple tabs on the same berth share one editable current run. A separate run for each player/profile would require distinct save slots. The campaign's guided help still exposes a single solution step with no way to compare legal alternatives.

## V3 · 1.2.0 · functional content 532a24045880

**Goal.** Show what a forced turn costs. Twiddle allows either direction on a selected square; Hinge Harbor fixes the directions. The single V1 hint concealed alternative shortest routes and moves that immediately exhaust the recovery budget.

**Change.** The route chart previews any live legal move sequence without touching the saved attempt. Each choice reports exact remaining distance and budget margin. A mini-board shows the resulting arrangement and the number of distinct shortest continuations. Players can undo a draft step, abandon the chart or apply the chosen prefix. A changed live board prevents a stale draft from being applied.

**Check.** Ran `node tests/strategy.js` and read back its JSON. An independently written forward search accumulates the number of shortest sequences while walking from each tested position toward its goal. It agreed with the game's reverse-distance recurrence for all eight authored starts and all 20 immediate branches. Seven of those choices already leave insufficient budget. With both rotation directions allowed on the same board, three levels require two fewer turns. Dry Dock retains par 8 but admits 28 shortest sequences, compared to 7 under the fixed arrows. [Full comparison](../evidence/strategy-comparison.json)

**Browser check.** On Pilot Wharf, selecting A in the chart showed five more turns and a one-turn budget deficit; the live counter stayed at 00. Back, B, Escape left the live board untouched. Charting B then A and applying it finished at par. Tested touch charting at 390 px and all three hinge choices at 320 px. Re-ran the eight-level campaign and persistence regressions. Opened the resulting desktop, mobile, route-chart and final-state PNGs. The initial small-screen chart inherited a target-grid placement intended for the manifest; scoped that rule and reopened the mobile image to verify that the miniature and distance now sit side by side.

**Remaining issue.** The comparison quantifies graph structure on the eight authored boards. We have no human evidence connecting route multiplicity or rule asymmetry to perceived difficulty. Mobile results use Chromium touch emulation.
