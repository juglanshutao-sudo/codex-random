# Hinge Harbor V1 · independent play review

Reviewer task `/root/p15`; frozen revision `8d1d831`. Goal supplied before review: turn coupled rings to dock numbered cargo in limited moves.

## Blind screenshot pass

Only desktop.png and mobile.png were opened at this stage. Both show six high-contrast numbered crates, two circular arrow controls anchored between sets of four and a physically separate 2 × 3 manifest. I could infer which four crates would move. I could read the target order, par and remaining moves at both sizes. The small curved arrows make the first glance at clockwise versus anticlockwise harder than identifying the hinge itself. The second hinge overlaps both crates in the central column, but its relationship to the first hinge becomes clear only after actually trying a turn. The desktop leaves useful room for the board; mobile keeps the entire board and both hinge controls in view. The inactive-looking undo/restart controls seem consistent with a fresh game. No obvious overflow in the supplied images.

## Entry point and checks

Python 3.12.14, Playwright synchronous Python API, Debian Chromium 156.0.8078.79; `src/game.js` SHA-256 `aaa7784bdc4dab0f1acbaaa5f61db15b13f278b39b3b9a6c4da9802d2f7eb3e6`. Ran `python3 /tmp/p15/review_p09.py` against a loopback HTTP server rooted at the frozen source. The script opens Chromium → normal page → same-origin second tab and separate 320 × 620 touch context. Repeatable steps and outputs follow.

- Fresh board `245163`, 00 turns. Tab → Enter opens Field guide. B while modal was open did nothing. Escape → Tab → Tab focused “Turn hinge A clockwise”. Enter changed the board to `125643` in one turn. Z undid it. Hint identified B counterclockwise, shortest route 2.
- Press B, close tab, reopen the URL in the same profile. It restored `253146`, 01 turns. A gave `123456`, “Cargo docked. You matched par.” Replay → Next → Exit correctly returned to solved, 02 turns. The save and replay cover this game's record output; the product does not advertise a transferable file.
- Salt Steps: six A presses exhausted the limit; a seventh (B) did nothing. Undo restored turn 05. Touch B then A solved Pilot Wharf at 320 px. Deepwater hinge C accepted touch, scroll width and inner width both 320 px, zero animations with reduced motion.
- Read design references. Twiddle confirms four-tile rotation and left/right reversibility. Fixed one-way hinges materially change shortest routes here. Sixteen supports the read-across number goal; its movement affects an entire row or column. The BFS reference supports directed unweighted path length, while human puzzle difficulty still has no empirical calibration. [Twiddle](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/twiddle.html) · [Sixteen](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/sixteen.html) · [BFS](https://cp-algorithms.com/graph/breadth-first-search.html)

## Findings

1. **Must fix — saved work silently lost with two ordinary tabs.** After solving Pilot Wharf, duplicate/open a second tab at the same origin. In tab 1 click Next berth and play A in Salt Steps. Tab 1 shows Salt Steps / 01. In stale tab 2 press Z on Pilot Wharf. Refresh tab 1; the page is now Pilot Wharf / 01. Open Salt Steps in the berth picker: **00**, the other berth's saved move is gone. `src/game.js` persists an entire tab-local snapshot. Merge per-berth changes with the latest save (preserve achieved bests) or synchronize tabs before accepting input. Exercise this exact cross-berth case alongside single-tab restore.
2. **Secondary — partial valid save loses earned replay.** Populate the same origin with `{"berth":0,"runs":{"0":[1,0]},"best":{}}` at key `hinge-harbor.v1` and reload. Solved board with “matched par” appears but Replay best run is absent. A solved, validated run is itself evidence for a best candidate. Reconcile saved runs and bests on load. This required deliberate degradation of browser storage.
3. **Legibility opportunity.** A player looking only at the two arrows has to distinguish two small near-circular marks. The text hint and control names disambiguate. A slightly longer terminal arrowhead or visible direction preview would make the rotation easier to predict visually; verify on the smallest board.

**Decision: request changes for finding 1; gameplay, keyboard, mobile and single-tab restore passed.** I did not test player difficulty or screen-reader speech output.
