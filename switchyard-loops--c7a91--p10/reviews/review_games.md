# Independent game and art review

Project 20261202-c7a91-P10, reviewer task /root/review_games, V1 commit 874f3ab8578031111f3cc93bb9db3ddfb8d5f9ee. All 26 blobs in the project tree were verified by Git object ID before the private HTTP/browser run. No implementation edits.

## Blind visual read

Before viewing source I inspected evidence/v1-desktop.png and evidence/v1-mobile.png. Lime links B to G; a dashed E marks the requested B–E endpoint. The salmon ring is isolated and the orders show 1/0 closed loops, 4/6 linked, par 2. Hatching and locks distinguish the two fixed tiles. The pair status, tracing and legend survive the mobile stack. The editable squares have subtle center dots, so the introductory instruction carries much of the burden of making the flip discoverable.

## Functional and reference checks

- Ran `node --test tests/core.test.mjs`, `node tests/spike.mjs`, `node tests/demo.mjs`, and an independently written Playwright driver, `python /tmp/c7-games-review/p10.py /tmp/c7-games-review/p10v1`, against the Git-verified project in Chromium 156.0.8078.79. Reviewed src/engine.js, charts.js, drawing.js, app.js, index.html; compare the shipped evidence/v0-summary.json and demo.json.
- Direct UI actions confirmed the first diagram reports B → G, target E, and the F pair traces to E. Clicking a lock preserved zero moves. Enter on B1 changed the loop count to 0 while retaining 4/6 pairs. Reload kept the move and Undo restored the ring. B1 then C2 completed all six pairs in two. Stepping forward and backward in replay restored both the ring and pair counts. The independent CLI demo reproduced masks 35 → 33 → 1.
- Chart 5 seed 4294967295 generated a fresh four-by-four. Its share link preserved that exact unsigned seed. Six hinted moves cleared a par-6 chart. An address with chart 0/negative seed and a saved history containing locked tile 2 both recovered. At 320 × 660 the document was 320px wide, tapping an edge and a free tile reported the correct trace and move count. No JS page errors or console errors.
- Consistent with Net, a click changes local connectivity; unlike a sole loop target, the pass condition combines all endpoint pairs and ring count. A1/B1 first-layout trials expose independent outcomes and align with the chart’s stated objective. Tantrix and Loopy supply relevant comparisons for tracing and counting, but neither reference establishes human difficulty or accessibility. The generated seed sample, single Chromium engine, screenshots and touch emulation are the limits of this independent check.

## Finding and required retest

**Tile orientation is absent from the accessible switch state.** With an unlocked tile focused, inspect A1, press Space, then inspect the replacement control. Both accessible names read “Flip tile A1”; neither has aria-pressed or text describing the two bends. This makes the rule’s local input invisible to a player using the accessibility tree. Provide the bend pair in the accessible name or description, including fixed tiles, and update it when the mask changes during a flip, undo or replay. Retest the before/after accessibility snapshot and confirm the ports selected by the new pair reflect the displayed state. The visual pointer/keyboard mechanisms and puzzle acceptance passed.
