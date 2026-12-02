# Development record

## V0 · distinguish approach from withdrawal in original endgames

Proposed an offline game and tested the highest-risk claim before building its interface. Enumerated capture relays including each legal stopping point, considered constrained sparse positions, and selected two where the same opening step requires opposite capture modes. The fork has six legal complete turns with a sole one-turn clear of length three. Crosscurrent has thirteen and a sole clear of length five. Rejected branches retain Basalt stones. Run `node spike.cjs`. [V0 output](../evidence/v0.txt) · [Charter](charter.md)

## V1 · full game, studies, board history and rules

Implemented Fanorona-tsivy on 45 intersections, forced capture, quiet slides, contiguous line capture, optional continuation, visited-point and last-direction restrictions. The full game’s computer evaluates a bounded set of own turns against the opponent’s replies. Added an inspectable snapshot after every step, including the individual steps of a computer relay. Authored both studies as one-turn challenges. All assets are rendered locally.

`node verify.cjs` checks independent published diagram examples, opening shape, weak/strong intersections, quiet slides, forced captures, history, optional stopping, and concrete opponent choice. `python3 -B oracle.py` independently enumerates capture trees in a coordinate-set representation and verifies each study’s sole clear. `python3 -B browser_check.py --capture` completed both studies, a full game of 29 steps against the computer, complete stepwise review, a voluntary stop, and desktop/phone controls. Browser positions and outcomes are in [the transcript](../evidence/browser-run.json).

Desktop inspection at 1280 × 900 showed counters centered on the intersections, legal destinations and the side panel’s rival capture lines. The first 390 × 844 capture showed that the title squeezed the board selector into a narrow slice. Moved that selector onto the upper mobile row and increased the board’s coordinate type on small screens; rechecked the screenshot and control width. [Desktop](../evidence/desktop.png) · [Mobile](../evidence/mobile.png)

## V2 · independent play review and interaction corrections

The independent reviewer inspected the desktop and mobile images before reading the source, played both studies and two 39-step full games, reconstructed the moves from visible boards and checked the edge geometry. Findings were reproducible at the capture decision. Confirming Approach removed the focused control, so the browser sent the next arrow key to BODY. At 360 × 640, the second control began at y=698. Both modes outlined all three candidate stones. [Blind first look](reviews/P09-visual-first.md) · [Independent review and raw evidence](reviews/P09-visual.md)

Moved the paired capture buttons directly under the board. Pointer hover and keyboard focus now mark just the stones that choice will remove. A confirmed move restores board focus at its destination. Completing the study focuses its result. The browser test reproduced the prior over-highlighting before the change. It now tabs between F3/G3 and C3, commits Approach, and clears the study entirely by keyboard. A separate keyboard-only run selects Withdraw and clears Crosscurrent in five steps. Both terminal headings receive focus. On a 360 × 640 touch viewport the two complete buttons share y=479–532, with the entire board above them at y=282–471. The player then cleared the five-step withdrawal study. Inspected actual opening, capture and phone images. [Short-phone decision](../evidence/mobile-choice-360.png) · [Measured bounds](../evidence/browser-run.json)

## V3 · replay a portable, validated scorebook

The GNOME reference can save and reopen games. Reedline V1 retained its history only until the page closed. Added a versioned JSON scorebook for complete games and partial relays, a file picker, explicit turn boundaries and a keyboard-operable review slider. Reopening a record recomputes the board from legal moves and derives the outcome, so the full 29-step game can be studied in a fresh session. A temporary archive view preserves the live game and its ongoing relay.

The regression suite tested a partial relay, a voluntary stop, a solved study, a quiet move during forced capture, repeated direction and revisiting, a move after termination, unknown record versions and the shared threefold/80-quiet-turn adjudicator. Chromium exported a real game, reopened it and matched all 29 recorded actions and the terminal board. A tampered first move was rejected while the prior board remained available. Returning from the archive restored an active relay. A separate unfinished relay was exported, reopened after a page reload and traversed using the slider. [Example JSON](../evidence/full-game.reedline.json) · [Browser result](../evidence/browser-run.json) · [Record fixtures](../record-check.cjs)

Run `python3 -B verify.py` to repeat rules, opponent, study oracle, record and real Chromium checks. Tested on desktop Chromium and its touch emulation. Physical mobile hardware and screen readers remain untested. The computer uses a two-ply bounded search, imported games are review-only and exported records attest to legal moves without authenticating their authors.
