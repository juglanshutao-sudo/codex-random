# P16 independent V1 functional review

Reviewer /root/p15. Inspected engine.js, map.js and app.js from 6c808d84fd0ea1d91e499f1ca22d0f8425a8d6a3 after the blind screenshot report. This version builds connected graphs, filters candidate rooms by at most one false claim, and checks every possible answer group for a survey strategy within budget. A trusted answer filters the pool; submitting before uniqueness does not resolve the case. The save reader checks budgets, room identity and case/receipt consistency.

A separate Python + Chromium touch run (375 × 800) reconstructed edges from visible SVG corridor paths, room positions, door labels and the displayed three statements. A breadth-first traversal gave the distance from each room. Independent exhaustive minimax of the displayed survey options selected a question with worst-case depth within budget, then used only the rendered answer to continue. The script did not access the game's target, solver, distances, certificate or localStorage.

| Case | Chosen survey room indices (zero based, in reading order) | Independently deduced | Actual receipt |
|---|---|---|---|
| 1 | 1 | 琴室 | 投递签收 |
| 2 | 8, 5 | 藏星阁 | 投递签收 |
| 3 | 2, 5 | 书斋 | 三案结卷 |

All three receipts supplied nine room explanations, survived reload and allowed progression or replay. Replaying case 3 and deliberately sending to a different room after uniqueness produced 退件回执. No additional blocking defect observed in these campaign states. The visual findings require review of the final map.
