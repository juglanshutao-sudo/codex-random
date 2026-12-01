# P10 independent product review

Reviewer `/root/p08` did not implement Isotope Urn. Before looking at code, I opened the four actual V1 screenshots in `isotope-urn--5abd1a--p10/evidence/v1/` on 2026-12-01.

## Blind observation

Both opening sizes made the first action clear. The desktop bench places lenses next to the jar and the scan. The mobile layout keeps the same sequence in one column. On both play screens the three observations, 09/12 unseen, blue selected lens, highlighted Shoal and visible File identification button make progress legible. The only record with an assay action is the ambiguous reading.

The profile rows have three tiny symbols with counts and no visible material key, especially hard to interpret on mobile. No Azure lens is shown, so the identity of the middle symbol cannot be recovered just by comparing lens labels. Add a legible Amber/Azure/Pearl key by the rows and a readable accessible label per candidate. The Campaign icon renders as a small empty square on both sizes. Compare the final captures after fixing or removing the missing glyph.

## Functional run and fixes

I extracted the project from `da8b2ce` with `git archive` into a separate directory, read engine.js/app.js and launched the site in headless Chromium over loopback at a 390×844 viewport. Browser policy blocks file URLs in this environment; loopback exercised the normal DOM controls.

Using default seed PELAGIC-07 I scanned through the Pearl lens, assayed a split, verified the 2/3 remaining balance and reloaded the page. The full reading log survived. In each of three rounds I canceled filing, verified the round remained playable, then committed profile A. The campaign concluded with 0/3 and 0 points. Correct profiles were Atoll, Cirque and Trench. The campaign exported nine actions. A V1 replay of the first scan confirmed a contradictory bench state: the log reported Pearl but the highlighted disabled lens showed Amber. Owner `/root/p10` was notified.

I separately opened both V2 play screenshots. Each now shows a name and shape legend directly above the candidate rows, and the Campaign arrow renders at both widths. Screen reader labels already described individual materials at V1. Verified final functional code with SHA-256 prefixes app.js `c908873f838e` and engine.js `326c80f38e26` on Chromium 156.0.8078.79. A replay now highlights Pearl after the Pearl scan, rewinding to the start highlights Amber, returning to play restores Pearl and both next-round replay starts highlight Amber. Exporting, reimporting, replaying all nine events, backing up, exiting replay and opening an invalid-version record all worked. The live campaign remained intact. No runtime page error occurred.

I opened the V3 forecast: both lenses showed a 33% match chance and 0.105 bits before any reading. A separate enumeration of all ordered four-grain draws, with named individual grains and no replacement, checked the exact-profile posterior, both lens match chances and both gains for evidence masks 1,6,4 in all three rounds. All comparisons passed to 1e-12. Reproduce with `python3 _lab/batches/20261201-5abd1a/reviews/p10-model-check.py isotope-urn--5abd1a--p10` from the repository root. This covers the tested evidence sequences and user flows. The campaign is a seeded local deduction puzzle and its record is a portable move transcript.

The final README documents the tested localhost entry point, campaign mechanics and file-URL limitation. I reopened demo/campaign.json using the engine: 36 moves, two correct, 226 points, matching the README. The five entries in evidence/final.sha256 verified, and the engine regression suite passed. Product review passes for the local browser game, including the visual and replay corrections.
