# Stage record

## V0 · Feasibility

**Objective.** Verify that the endgame solver can enumerate every closure and produce a checkable value on ordinary hardware. Stop when an analytic singleton, a known public roll, and a seeded legal move all pass.

**Change.** Encoded all 512 open boards, ranked full subset choices by exact expected remaining points, and added a deterministic action replay.

**Executed.** `node tests/spike.cjs`. The initial expectation is 11.021120546 points. On HARBOR-09 the opening 3 and 5 legally close 8. A lone 1 has expected leftover 5/6. A lone 9 has expectation 8. Six legal decompositions of 8 are recovered.

**Open at V0.** Browser play, persistence, a complete campaign, and independent model checking.

## V1 · Complete campaign

**Objective.** Make legal sums playable at a real table and give each decision a reproducible explanation across a complete three-round session.

**Change.** Added a responsive shutter board, scorecard, exact move comparisons, turn-by-turn review, three-round results, seed entry/replay, validated save reconstruction, keyboard controls and touch input. The browser runs entirely from static local files.

**Executed.** `python3 tests/model.py` matched all 6,132 nonempty board/total pairs and 512 expectations against an independent Fraction oracle. `node tests/campaign.cjs --example` completed each of 128 seeds twice. `python3 tests/browser.py --capture` completed HARBOR-09 using the visible controls at 1365×920, 390×844 and 320×740, reloaded a partial selection, checked the scored result after reload, and verified the alternate seed table-6 closes on a single die. All observed page requests were loopback-local. See [model](model.txt), [campaign](campaign.txt) and [browser](browser.txt).

**Visual inspection.** Opened [desktop](desktop.png), [mobile](mobile.png) and [comparison](compare.png) captures. The first desktop/mobile render showed a missing diagonal-arrow glyph; the three small desktop header marks did not render on the installed font. Replaced the arrow and used standard numeric marks, then reran the session and opened the replacement desktop/mobile captures. The selected shutters, dice total and confirmation action are visible together at both widths. The narrow rail wraps into five and four shutters.

**Open at V1.** Independent V2 review is pending. For V3, an exact perfect-finish objective compared with minimum expected points could quantify the competing strategies; it is not included in the V1 claims.
