# Methods and iteration record

## V0 · Does the costly choice survive a greedy baseline?

Goal: find a five-bone opening, a seven-bone directional sacrifice, and a nine-bone hand in which a tempting move sacrifices a future scoring bone. Search budget was 2,000 deals per size. The standard double-six deck has 28 distinct unordered pairs. A fixed Python random stream with seed 91201 samples a starting pair and an ordered rack without replacement. The selected deals are pinned as authored chapters after the search. They illustrate specific puzzles and do not estimate the frequency of traps in random hands.

Change: implement an independent recursive oracle with ordered live ID lists. Each child removes both the played ID and the neighbor by modular list index, flips one endpoint, and sums the move reward. Separate L and R actions are distinct even with matching endpoints. Terminal histories contain each stable tile ID, side, burn and gain. Greedy chooses the largest immediate gain, then the lowest position letter, then L before R. Optimum takes the highest terminal total.

Test: an early nine-bone candidate scored 32 optimal versus 19 greedy, but the greedy opening burned G and the optimal route never played G. The points difference alone did not establish the proposed sacrifice. Tighten the filter to require the greedy first burn to appear on a winning play and the final best move to award the equal-end bonus. Also require a five-tile opening with a nonblank A and an optimal score of at least 13. Run `python3 tools/probe.py --write` to generate the accepted results. Trial 62, 25 and 59 respectively passed. All attempts and complete selected-deal leaves are in `evidence/probe.json`. The strongest first-turn reward in the final deal is 7 and the best possible subsequent terminal score is 19.

Remaining: an exhaustive oracle proves scores on these fixed boards. Teaching value and discoverability require an interface and independent review.

## V1 · Complete offline play and replay

Change: implement an independent JS engine with an oriented chain and permanent slot array. Neighbor search walks numeric ring indices while skipping inactive slots. Implement the fixed-position table, score slip, selectable placement costs, chapter progression, hints, local resume, undo/redo, import and stepped replay.

Test: `python3 tools/verify.py` compares exact score, ordered IDs, side, burns and each gain for all 5 + 20 + 61 terminal histories, replaying each through the JS reader. Repeated pips, orientation, bidirectional choice, wrap-around, no final burn, terminal conditions and malformed replays are covered. `python3 tools/browser_check.py --capture` drives real Chromium over a loopback-only test transport. The desktop run wins 18, 26 and 28, undoes and redoes each final placement, then reconstructs every route. It reaches 19 on greedy, rejects a forged burned E on turn 2, reloads a partial hand, and plays a touch move from the final deal. See `evidence/browser.json` for machine-readable outcomes.

Visual self-inspection: examined the opening, completed and mobile screenshots. Replaced an unavailable glyph on Replay desk and enlarged desktop bones for legibility. A horizontally scrollable chain accommodates the smaller phone table. The mobile controls follow the table in normal vertical flow.

Remaining at handoff: independent functional and blind visual review. A substantive follow-up candidate is an optional branch comparison that explains the opportunity cost of alternative first moves from the exact current hand, using the verified solver.

## V2 · Independent campaign replay

The reviewer completed all three chapters at desktop and 320-pixel touch widths and independently enumerated their terminal routes. The UI remained operable, including horizontal movement inside the final chain. The review recorded no release defect. This phase was a verification of V1. See [the play record](reviews/review_creative/report.md).

## V3 · What a sacrifice costs

The V1 hint named a winning move without explaining the cost of its alternatives. The optional Compare moves sheet calculates the best achievable final total after each legal move at the current position. Burn, immediate gain, reachable finish and foregone points appear side by side. In the final chapter E-right gives one point but leaves 28 reachable; the strongest immediate reward of seven leaves at most 19. An independent fixed-deal oracle checks every branch at every reachable history of all three chapters, including ties and hands already below the chapter target. See [the comparison on a phone](evidence/comparison.png). The comparison is exact only on these authored, fully visible, deterministic racks.
