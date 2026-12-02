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

## V2 · Independent review fixes

**Objective.** Protect completed turns from stale tabs and make every compared move selectable. The independent V1 review reproduced lost progress by closing 8 in tab A and selecting 3 in tab B. Running that sequence on V1 in Chromium returned “Make a total of 8” after tab A reloaded, reproducing the regression.

**Change.** Every write now checks the last observed snapshot under a same-origin Web Lock, or under an IndexedDB read/write lock where Web Locks are unavailable. Writes include a revision. Storage, focus and page-show events refresh sibling tabs. A stale interaction reopens the latest position, closes any obsolete dialog and displays a notice. Pages no longer write a save simply by opening. Existing V1 saves still replay. Every compared move now has a keyboard/touch selection control.

**Executed.** `python3 tests/multitab.py` drove two actual tabs in three independent contexts. With normal notifications, tab B updated automatically after the closure in tab A. With delayed notifications, a stale dialog in tab B attempted to select 3 + 5 and recovered the latest state. The delayed-event case also passed with Web Locks unavailable and IndexedDB providing serialization. Both tabs then rolled and restored turn two. See [two-tab output](multitab.txt).

**Open at V2.** The chance of a perfect finish uses a different objective from expected score. A player could not yet compare them. Final independent retest belongs to the separate reviewer.

## V3 · Competing exact strategy objectives

**Objective.** Allow a player to investigate a perfect round as well as a low campaign score, and show an actual choice on which those goals disagree.

**Change.** Added a second exact policy that maximizes zero-point finishes, breaking ties by expected points under the same policy. Each policy propagates both expected points and the probability of closing all shutters. The comparison dialog lets the player switch goals, inspect both outcomes for every legal move, and select a particular row. Regular scoring and existing seeded campaigns are preserved.

**Executed.** `python3 tests/model.py` independently evaluated all combinations with Python Fraction arithmetic over individual die outcomes. All 512 boards agreed for both policies and both metrics; 52 board/roll pairs had strict competing optima. The initial perfect-round probability was 9.718715% under the existing policy and 9.761372% under the new one. See the [complete model output](model.txt).

**Playable evidence.** In seed table-193, shut 7, 9 and 8, then roll 12. On desktop and a 320 px-wide touch viewport the browser switched the recommendation from 3 + 4 + 5 (4.33 points, 20.74% shut) to 1 + 5 + 6 (4.37 points, 21.67% shut) and actually closed the latter selection. The standard three-round campaign still ended at 35 across all three tested viewports. The two-tab suite also passed with the final strategy controls. The [desktop](finish-desktop.png), [narrow](finish-compact.png), [default comparison](compare.png), and [mobile board](mobile.png) captures were opened and visually inspected. At 320 px the headline and column titles wrap, but the two goals, metrics, arrows, and all five moves for this position remain visible without horizontal scrolling.

**Remaining scope.** Supported browser evidence covers Chromium with emulated touch dimensions. Physical touch devices and other engines were not exercised. The two strategies and deterministic tie breakers apply specifically to the documented nine-shutter rule.
