# P12 · 退潮以后

Target: Use tide-dependent distance reports to prove one possible hiding place before digging.

Project: `tidal-cache--891262b57f--p12` at `ad5b7eded3a9262eeefcf5950bd857ca9f826b60`.

Independent reviewer: `/root/review_creative`. I did not participate in implementation. Environment: Debian Linux, headless Chromium 156.0.8078.79, Python 3.12 with Playwright, local HTTP. The screenshots were reviewed before opening the code, design rationale or test results. The review copy was assembled by comparing every file with its pinned Git blob ID using `git ls-tree -rz <commit> -- <project>` and recomputing the Git blob SHA-1.

## Blind review of supplied screenshots

The chart, labeled grid, tide-dependent terrain and survey notebook make the task visually coherent. An outlined square highlights the active location; crossed diamonds, the checkbox and remaining candidate count connect the notebook to the map. The controls expose the current wharf, tide and scarce survey tokens. The results and actions move under the map on mobile, so a player must scroll between the map and the survey action, but the map remains readable and the tile inspector stays directly below it. The red-tinted disabled survey button on an already surveyed combination could initially look actionable. Both screenshots show a game in progress rather than onboarding.

## Independent operation and output

I read `engine.js`, `boards.js`, `chart.js` and `game.js`. In `python run12.py` I collected the candidate/wharf locations and currently submerged tiles from the visible/accessible grid at each tide. A separate Python routine computed four-neighbor BFS distances and two-step bins, then searched partitions recursively to select a minimum worst-case question for every possible hidden site. It used no engine functions or hidden target to choose queries. I clicked the recommended controls and consumed only the reported answer, checking the browser's remaining count after each query. I reloaded after the first report, marked and reloaded the surviving site, confirmed the dig, opened route replay and refreshed the completed case.

```text
case 0 24 candidates 12 minimax depth 2 branch [(0, '5–6 步', 4), (1, '9–10 步', 1)] deduced F3
case 1 0 candidates 14 minimax depth 3 branch [(0, '5–6 步', 4), (3, '1–2 步', 2), (6, '3–4 步', 1)] deduced E3
case 2 999999 candidates 13 minimax depth 3 branch [(0, '3–4 步', 4), (3, '7–8 步', 1)] deduced E1
mobile {'width': 360, 'scroll': 360}
browser errors: []
```

Query numbers are three wharves × three tides in display order and each tuple ends with the surviving site count. All three boards returned `定位成功`. Repeating case 0, guessing F3 before surveying returned `命中但证据不足`. Digging a different site returned `错址`. Repeating a survey was disabled and seed 1000000 was rejected. The first case reproduced the printed README example. Supplementary `python experiment.py --check` and `node tests/logic.js` returned optimal depths 2/3/3, 24 oriented charts and 7,776 oracle observations.

## Scope and verdict

**Pass for the three seed cases operated, the per-chart deduction budgets, negative outcomes and browser persistence.** The finished notebook and map form the output for this game. The current session lives in the browser; the game reproduces puzzles via chart and seed. The contour art is interpolated while four-neighbor traversability applies at tile centers. This makes a visually thin channel or connection insufficient evidence by itself. The inspector and tile symbols give the actionable rule. Mobile requires scrolling between a surveyed chart and its controls. Time-to-solve, learning difficulty and fun for new human players were not measured.

## V3 blind visual recheck

The bottom mobile controls expose the latest answer, token count and survey action while the map remains visible. A dashed neutral surface conveys a spent survey combination. The strategy sheet gives the number of possible sites, remaining budget, minimum cost, and possible outcomes of the suggested query; no site coordinate is named in the displayed hint.

## Independent release-candidate decision · 2026-12-01

Pinned and actually operated `a34fa312abd21229daaba0559dbf862e4724a48f`. Original comparison revision: `ad5b7eded3a9262eeefcf5950bd857ca9f826b60`. Environment: Debian Linux, Chromium 156.0.8078.79 and Python 3.12. Both project snapshots were independently checked against their Git blob IDs before serving them on loopback.

On the original revision the survey button began at y=938.77 in a 360 × 740 viewport and there were no fixed map-side survey controls. On the release candidate I ran the mobile station workflow at 320 × 640, 360 × 740 and 390 × 844. Each made two queries and displayed the second receipt while scrollY stayed 0.

In my own browser probe I reconstructed the three charts' water and ports from their visible controls. A Python four-neighbor BFS and an exhaustive minimax search on the resulting report partitions supplied an oracle. I opened the strategy dialog before each observation. The displayed count, budget and minimum cost, each proposed query's worst-case cost, and every displayed branch's surviving-site count and remaining cost matched the oracle. Preview consumed zero tokens. All three assisted games reached “定位成功” and retrospective step zero recovered the original uncertainty. The game seed and initial (sites, tokens, minimum queries) were **24 (12,2,2), 0 (14,3,3), 999999 (13,3,3)**. For example, after 5–6 steps in the first case, half-tide gave four possible reports: blocked, 5–6, 7–8 or 9–10. All four branches contained one site with zero further queries. After deliberately spending the first token on query 3 at seed 24, **4 sites, 1 token and a minimum of 2 queries** remained. The UI correctly reported that success could no longer be guaranteed. No guess was disclosed by the recommendation.

The supplementary exhaustive tool returned `certifiedPublicHistories=18104`, `independentlyCheckedBranches=17448`, `overBudgetHistories=5360`, `winningGuidedPaths=312` over 24 oriented charts. My UI probe exercised eight live strategy decisions and one deliberate over-budget counterexample.

**Signed decision — pass.** Strategy guidance accurately represents observed knowledge and scarce queries in the cases checked. The fixed mobile station closes the initial scrolling issue for the core survey loop at the three tested sizes. Human difficulty, educational effect and enjoyment remain unmeasured. Independent reviewer: `/root/review_creative`, 2026-12-01.

### Reproduction from the integrated project directory

The same portable reviewer probe runs from either snapshot. Set `CHROMIUM` if Chromium is outside PATH. Python dependencies: `playwright`. In the following commands, the current directory is this project in a full repository clone that includes the final review, and Node is available for its supplementary checks.

```sh
probe="$PWD/reviews/creative_probe.py"
project_dir="$(basename "$PWD")"
repo_dir="$(git rev-parse --show-toplevel)"
old_tree="$(mktemp -d)"
new_tree="$(mktemp -d)"
git -C "$repo_dir" archive "ad5b7eded3a9262eeefcf5950bd857ca9f826b60:$project_dir" | tar -x -C "$old_tree"
git -C "$repo_dir" archive "a34fa312abd21229daaba0559dbf862e4724a48f:$project_dir" | tar -x -C "$new_tree"
(cd "$old_tree" && python "$probe" --baseline)
(cd "$new_tree" && python "$probe")
cd "$new_tree"
node tests/strategy.js
python tests/mobile_station.py
```
