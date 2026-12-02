# Independent final verification · Tilt Orchard

**Pass at dd55463eb6d556d47e7f37eb90e2057c6dff3212.** Reviewer /root/p15, author /root/p09. I reproduced all three original problems at V1 and retested their triggers against an isolated archive of the V3 revision. All three are closed.

| Finding | Independent retest on Chromium 156.0.8078.79 |
| --- | --- |
| R1 · stale tab erased harvest | Opened two tabs, completed Windfall Lane with Left–Up in A, selected Plum Crossing in the older B, then reloaded A. The atlas still showed one harvest and Best 2. The supplied regression also passed in reverse tab creation order while preserving partial progress on a third plot and choosing the shorter of two wins. |
| R2 · native replay focus | Focused Replay harvest, opened with Space, then pressed Space twice without refocusing. Focus stayed on Next after step 1, moved to Return at 2/2, and returned to Replay harvest after Space. The regular Replay toolbar opener was also verified by the regression suite. |
| R3 · offscreen budget | At 320 × 568 the budget lay between y=201.3 and 217.3, the full board between y=261.9 and 501.9, with no horizontal overflow. I changed the budget from 4 to 3. The supplied independent-review regression repeated this with a real emulated touch swipe. |

## Forecast assessment

I used Plum Crossing, separately from the supplied Hedgerow Gate case. On a leftward scout Apple was predicted to stop on D3 behind Pear, Pear to remain on C3 against a hedge, and Plum to stay at A2 at the edge. Escape preserved all three starting positions and the full eight-tilt budget. In a rightward scout Apple was predicted at F3 against the boundary, Pear at E3 behind Apple, and Plum in its matching B2 basket. Enter produced those two final positions and one harvested Plum, leaving seven tilts. The original engine oracle also passed all 15,236 transitions and the V3 endpoint/distance checks.

## Evidence examined

I opened desktop-v3.png, mobile-320-v3.png, mobile-v3.png, scout-v3.png and harvest-v3.png from the frozen commit as images. Both narrow views show the remaining budget next to the plot number, and buttons sit beneath the board. The scout image shows the projected path over the Hedgerow Gate board and text identifying the rear fruit's blocker. The final season view retains the harvest count and replay entry point.

From the isolated checkout I ran `node tests/engine.mjs`, `python3 tests/browser.py`, and `python3 tests/review.py`, followed by my own two-tab, native button, viewport and Plum Crossing Playwright script. All exited zero. The campaign suite played all eight plots and reported zero uncaught page errors. Scope is Chromium on Linux with mobile emulation, keyboard and pointer input. Physical devices and screen readers were outside this review.
