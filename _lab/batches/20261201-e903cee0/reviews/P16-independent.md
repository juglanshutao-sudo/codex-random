# P16 independent review

## Image-only observations

The reviewer opened all four provided PNGs before reading the source, tests or design brief. The only initial context was the goal of alternating orchard cuts and parcel picks.

- Desktop: trees and their values are easy to associate through the tariff strip. A red dividing line and letter tokens identify the two sides. The preview shows A 24 points and B 16 points but leaves the valuation owner unstated. The next image credits B with 23 mill points. A player can reasonably read that as a scoring discrepancy before learning that each side has its own prices. Label the preview and identify what is known about the mill’s tariff.
- Mobile: board, costs and labels fit without visible clipping. The main cut controls appear below the board and tariff. In a typical phone-height viewport the boundary location and confirmation are below the fold. Consider an in-view affordance to move from survey to cut controls; test on a small live screen.
- Choice: the shaded mill-owned side, tiny M corners and legend distinguish claimed plots. The actively selected parcel uses a per-cell outline and A/B toggles. The first and second yield numbers are much more prominent than whose tariff generated them.
- Settlement: win/target and scores read clearly, with moves recorded below. On the first view, “Replay survey” and “Try another division” can both sound like restarting; distinguish watching a record from starting a new attempt. Tiny corner ownership markers are low contrast but reinforced by hatch direction and the ledger.

Functional/source review follows separately.

## Source and independent exercise

Verified all 22 supplied file object hashes against 30e8e044829dea7e4be65509a4d8cd5b64ad17c7, then ran both suites from an isolated copy. The code derives scores from allocated rectangles at the owner's tariff, exhaustively compares straight cuts and adversarial picks, uses a memoized rectangle/cutter/depth value, and reconstructs a saved record by checking the legal mill response. The private tariff is explained in How to play, and the cut preview has a desktop title attribute. Neither is visible beside the disputed number on touch.

- `node tests/oracle.cjs` matched 1,056 independent binary-valued positions over shapes through 3 × 2, both cutters, both evaluated owners and three search depths. Every authored board had success and failure routes. This checks guaranteed points for one owner's tariff under adversarial replies, not optimization of both tariffs at once. The oracle's exhaustive comparison covers small binary boards; the authored-board traversal checked coverage and attainable scores separately.
- `python tests/browser.py` passed Chromium 156.0.8078.79 on desktop and mobile. All three campaign contracts settled at 21/30, 45/21 and 24/50. Failed attempt, successful route, history replay, storage errors, keyboard and touch cases passed.
- Separate reviewer route on a 390 × 844 viewport: initial confirmation started at y=959, so it genuinely required scrolling. Enter offered the default cut: preview B was 16; the mill's ledger became 23. Space selected B on the following turn. Closed the page, opened a new page in the same browser context, and verified B remained selected with mill score 23. Enter banked B for 11. The next keyboard confirmation settled at 18/28, fulfilling the 15-point target.
- The game is playable end to end and these checks found no state-loss or solver discrepancy in the exercised domain. The clearest revisions are to label offer valuation in the normal flow and make mobile actions easier to reach. Seeded or authored comparisons should preserve the private-tariff rule.
