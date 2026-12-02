# Independent V1 review · Bitter Rectangle

Reviewer `/root/p09`. Target `121397e9a09c7b84f88af5b3707ed612d43114c3`. I did not implement this project. I reviewed the registered goal of choosing bites, avoiding the bitter corner, playing the opponent and inspecting strategy feedback.

## Blind visual reading

Before opening the source, I viewed the actual desktop, mobile and won screenshots. The maroon wrapper separates the play area from the cream turn slip. On both devices the gold skull singles out A1, the embossed beans identify safe squares, and axis letters/numbers make the turn record meaningful. The opening slip identifies whose turn it is, 14 available safe squares and where to ask for a hint. The win shot shows one skull left, zero safe squares and two follow-up actions. On the 390px screenshot the full board, turn count and hint button fit on screen. The static shots cannot show which chocolate will vanish in a real bite, nor whether an exported proof supports its claimed result.

## Executed checks

I unpacked an archive of the assigned revision into a temporary directory. I read the game, worker, solver and tests there, ran `node tests/engine.mjs` and `python -B tests/browser.py`, then served the archive to a separate Playwright/Chromium 156.0.8078.79 probe. The original source, assets and authored evidence were untouched.

- The supplied test matched 125 small boards to the bitboard oracle. In the browser I verified a complete six-bar campaign, explicit poison/cancel paths, replay, reload, the hint and certificate, keyboard selection and touch input. The six wins took 11, 11, 7, 11, 13 and 21 safe bites.
- I downloaded three distinct actual certificates and independently evaluated their positions using sets of occupied coordinates and a memoized recursive oracle. I checked each reachable node's outcome, outgoing legal bites, complete reply coverage at losing nodes, winning witness distance, child shape, and absence of unreachable certificate nodes. The opening 5×3 certificate had 43 nodes and an 11-bite forced win. The 8×6 certificate had 444 nodes and a 21-bite forced win. The losing [2,1] position, restored via two legal moves from a 3×2 free bar, had four nodes and two remaining safe bites. Its visible hint said “No forced win.”
- A malformed out-of-range move in browser storage reset to the playable starter board. A deliberate poison loss on the maximum mobile bar survived refresh. At 320×568 the 8×6 game had 26.5px squares, a 246px wide board and no horizontal overflow. These are Chromium touch-emulation observations.

## Findings requiring repair

| ID | Reproduction and observed evidence | Impact and requested retest |
|---|---|---|
| P16-R1 · campaign saves | Open A and B in one browser profile before either plays. Win First Batch in A using the hints. Storage contained `wins:[0]`. In stale B choose Campaign → Twin Strips. The new serialized record contained `wins:[]`. Reload A and open Campaign: First Batch has an empty completion badge. | Browsing or playing in one tab erases a completed achievement in another. Save campaign wins monotonically, independently of last-selected live match. Retest with interleaved wins, navigation and restart in both tab orders, preserving V1 records. |
| P16-R2 · solver startup | Serve worker.mjs with a module parse error and wait for startup to fail before interacting. Click Ask for a hint. After 1.4 seconds it remains disabled at “Reading position…” with the ordinary opening note. Click D3. After another 1.4 seconds the slip still says “Their bite. The chocolatier is choosing a square.” Reading the code confirmed that a startup error clears only jobs already in the map; a later message is sent to the terminated worker with no new rejection path. | A solver loading failure leaves both hint and opponent pending indefinitely, with no actionable state. Handle startup and subsequent worker errors for current and future requests, support recovery, and retest both error timings. Confirm that recovery preserves the entered human bite and produces exactly one reply. |

Author for both repairs: `/root/p16`. The V1 movement model, strategy claims and exported certificates passed the stated checks. The persistence and worker-recovery findings remain open at the reviewed revision. Entity-level screen-reader testing and physical device testing were outside this run.
