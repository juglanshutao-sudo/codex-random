# Hinge Harbor · release recheck

Reviewer `/root/p15`, frozen final `a4706f4d`, implementation SHA-256 `ff06cc7585c30e353ae414b6ce44a5908c32772820afa7ef5f4f9c87be506d05` (game.js) and `e53bbb71952b7c55da23d025ba83c7bb89e61e7952e3ea23ba75b9c9f944071c` (engine.js). Python 3.12.14, Playwright, Debian Chromium 156.0.8078.79. Served the frozen directory on loopback. Ran `python3 /tmp/p15/review_p09_final.py` and a separate Node forward breadth-first search on the eight start arrangements.

**Decision: pass.** Both prior save defects were resolved in the original reproductions. The route chart operated on a draft, preserved the live run until acceptance and rejected a stale preview after another tab changed that berth.

| Check | Observed |
|---|---|
| Independent tab saves | Solve Pilot Wharf; open second tab; advance first tab to Salt Steps, play A; undo Pilot Wharf in second tab; refresh both. Salt Steps retained turn 01. Pilot Wharf retained its own turn 01 and best replay. Frozen V1 lost the Salt Steps move. |
| Missing best | In a clean profile populate legacy key with solved current run [1,0] and empty bests. Reload produced 123456 and visible replay. Its first step showed 253146; exiting restored 123456. |
| Normal entry | Tab → Enter opened help and suspended B. Escape and two Tabs focused hinge A. Enter produced 125643; Z undid the turn. Hint named B. Tab close/reopen retained B at 253146; A solved at par. Salt Steps stopped accepting turns at six, then Undo worked. |
| Planner branch | On touch at 320 pixels: A preview needed five additional turns and was one over limit; B needed one additional turn with three to spare. Draft edits left the starting live count at 00. |
| Concurrent draft | In the first tab draft B; play A in another tab on the same berth; tap Apply in first tab. The draft was cleared, message “This berth changed. Chart a route from the updated position.” appeared, live count stayed 01 and board was 125643. Undo, draft B then A and Apply: 123456, two turns, matched par. |
| Plan metrics | Independent forward BFS constructed each four-crate permutation directly, counted equal-depth paths from each start to the goal, and compared with the game's reverse search. Distances/counts were 2/1, 3/1, 4/1, 5/1, 4/2, 6/2, 8/7, 11/1 in berth order. All agreed. |

**Visual and narrow-screen check.** Opened desktop, mobile, desktop route modal and mobile route modal images. Fixed arrow directions now have CW/CCW text as well as arrowheads. The mobile modal preserves cargo order and shows the budget cost on the options themselves. At an emulated 320 × 620, Deepwater retained all three choices, document width was 320 px and the dialog was 280 px wide with zero horizontal overflow. Its long content scrolled vertically (521 px client / 585 px scroll height); the third choice and Apply were reachable by touch. Reduced motion produced zero active animations. Direction abbreviations remain small at this size; the accessible button names spell out full directions.

The check covers Chromium emulation. I did not measure human difficulty or verify physical devices and other browser engines.
