# Last Shutter

A three-round solo game of Shut the Box with a reproducible dice stream, a scorecard that survives a reload and an exact comparison of every legal move. Play to minimize the points left open across all three rounds. The table starts with the first roll already dealt.

![A live turn with shutters 3 and 5 selected](evidence/desktop.png)

## Play locally

From this directory, run

```sh
python3 -m http.server 8090 --bind 127.0.0.1
```

Open **http://127.0.0.1:8090/**. The app uses local HTML, CSS, and JavaScript. No build, downloads, accounts, or external services are required. Use the same browser and origin to resume. Numbers 1–9 toggle shutters. Enter activates a focused button or the main action when the page body has focus. Use Tab to traverse the controls.

1. Select one or more open shutters whose numbers add to the dice total. Confirm with **Close shutters**, then roll again.
2. Roll two six-sided dice when the open total exceeds six, and one die at six or below. If no sum works, bank all remaining points. A shut box scores zero.
3. Finish three rounds. **Compare moves** previews each option's expected final score. **Review turns** shows every actual roll, available board and closure, with a comparison to the lowest expectation.
4. **New campaign** accepts a seed up to 40 characters, including a previously played seed. Starting replaces the current save. Identical seeds and decisions produce identical throws. Dice are keyed by seed, round number, and throw number, so an early end to a round does not shift the following round.

**Worked opening.** HARBOR-09 begins with 3 and 5. Both closing 8 and closing 3 + 5 are legal. Closing 8 leaves an expected 9.06 points, while closing 3 + 5 leaves 15.12. The difference is the expected cost before future dice are known. Following the lowest-expectation choices on this seed banks 9, 10 and 16 for a total of 35. See the [complete turn log](evidence/campaign.txt), [move comparison](evidence/compare.png) and [mobile table](evidence/mobile.png).

## How the advice works

A nine-bit mask represents the open numbers. For every possible total, enumerate the nonempty subsets of the open mask having that sum. For each total with at least one move, take the least expected score among the resulting smaller boards. A total with no legal move costs the current open sum. Average these conditional values over one or two fair dice according to the current board. The empty board costs zero.

The implementation represents a state's expectation with a BigInt numerator and denominator `36^k`, where `k` is the number of open shutters. Every successor has at most `k−1` open shutters, so averaging over 36 weighted outcomes is exact. Ties use ascending closure mask for deterministic replay. The interface rounds the resulting expectations to two decimals. The advisor only reads the open shutters and the observed total. The seeded generator is used for gameplay, independent of the fair-dice model.

The separately implemented Python Fraction oracle recovers **431830449503 / 39182082048**, or **11.021120546 points** on a fresh board. Choosing the highest available shutter first (then the next highest as a tie-breaker) yields **11.240393629**. These are exact-distribution averages for the specified rules, not promised results for any individual seed.

## Reproduce verification

From the project directory

```sh
node tests/spike.cjs
python3 tests/model.py
node tests/campaign.cjs --example
python3 tests/browser.py --capture
```

Node v24.22.3 and Python 3.12.14 were used. The pure model tests have no third-party dependencies. The optional browser test used Python Playwright 1.62.0 and system Chromium 156.0.8078.79 at `/usr/bin/chromium`. It runs a temporary loopback server. Omit `--capture` to leave the existing screenshots intact.

- The [model oracle](evidence/model.txt) independently builds tile combinations and considers individual die faces for all 6,132 nonempty board/total pairs. It compares the engine’s legal sets, optimal choices and all 512 state expectations.
- The campaign test replays 128 seeds twice through all three rounds. It also exercises blocked, shut and one-die endgames and rejects invalid histories. Raw counts and the worked example are in the [campaign log](evidence/campaign.txt).
- Chromium exercises real mouse, touch and keyboard input, local persistence, seed changes, move review, final scores and the successful one-die finish at multiple viewport sizes. See the [browser run](evidence/browser.txt) and [stage record](evidence/stages.md).

## References and scope

The intended player enjoys comparing strategy in a short solo dice game. The physical rulebook explicitly describes solo play. NRICH uses related classroom variants to ask learners how they would justify a particular choice. These sources motivate an inspectable move-by-move game and do not establish product adoption. The following documents were opened and read on 2026-12-02.

| Reference | Adopted capability | Difference or remaining gap |
|---|---|---|
| [Masters Traditional Games, Shut the Box rules](https://www.mastersofgames.com/rules/shut-box-rules.htm) | The physical nine-number rail, covered-number constraint, and six decompositions of an opening eight provide a concrete play and legality reference. | Masters lets players choose one or two dice once 7, 8 and 9 are covered. This game fixes the dice count by remaining sum. It has no multiplayer stakes or physical apparatus. |
| [Yale CS 474, Assignment #2](https://zoo.cs.yale.edu/classes/cs474/f2022/Assignments/shut_the_box.html) | Nine tiles, two fair dice above six open points, and one below or equal to six. The assignment's separation between expected outcome and optimal move informed the solver checks. | Yale models two players and expected wins. The campaign minimizes one player's expected additive score. Its numerical values are specific to that objective. |
| [University of Cambridge NRICH, Shut the Box](https://nrich.maths.org/problems/shut-box) | The prompts ask players to explain why they chose particular numbers. The move comparison and review give numerical evidence for that discussion. | NRICH supports up to twelve tiles and multiple arithmetic rules. The campaign keeps one nine-tile addition rule and has no classroom assessment. |

All game logic, visuals, and explanatory copy were authored for this project. External materials were consulted as references. No third-party source code, illustrations, fonts, or rulebook text were distributed. Text uses locally installed system font fallbacks. Four layout concepts and the selected mobile adaptation are recorded in [design notes](evidence/design.md). Local Codex Designer guidance informed the comparison and screenshot inspection; validation ran in Node, Python and Chromium.

**Limits.** The current save contains one campaign at this browser origin. Private browsing or clearing storage can remove it. The game targets current browsers with BigInt, native dialogs, CSS Grid and local storage. The tests use Chromium and emulated mobile viewports. Physical devices, Safari and Firefox were not exercised. Expected-score optimization is distinct from maximizing the probability of a perfect round.
