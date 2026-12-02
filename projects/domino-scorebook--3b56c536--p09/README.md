# Domino Scorebook · 翻骨牌簿

A three-chapter, full-information solitaire for players who enjoy solving a short hand twice. Each decision places one domino and permanently turns down a neighbor. A move ledger and a replay desk let you trace the difference between two routes, including a low-scoring opening that keeps the highest-scoring finish alive.

![Opening hand on the club table](evidence/desktop.png)

## Play

From this directory run the following command, then open **http://127.0.0.1:8000/**. An internet connection, install step and account are unnecessary.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Pick a bone in the clockwise rack and choose **Place left** or **Place right** on the score slip. Both buttons preview points and the exact bone that will turn down. A brass dot marks each playable bone. A striped back marks a burned bone and an empty outline marks a played bone. The Chapter tabs are available from the outset.

- Match a pip to an open end. A blank is zero. The game orients the tile for you.
- A left placement turns down the next face-up bone clockwise. A right placement turns down the next face-up bone counterclockwise. Skip used positions and wrap. The final bone has no sacrifice.
- Earn **1 + exposed pip**, plus **3** for equal ends after the move. The hand ends when nothing fits.
- Use A–I to select a position and the left/right arrow keys to commit. Standard buttons also support Tab and Enter. On a narrow screen scroll the chain horizontally to inspect older bones.
- Undo, redo, restart, or ask for a hint from your exact position. The browser keeps your current hand and mastered chapters on this origin when local storage is available. Redo history lasts for the current chapter session.
- After the hand closes, choose **Review this hand**. Previous and Next move reconstruct the original score step by step. **Replay desk** also accepts a copied code. A malformed or illegal route displays its first error and leaves your hand intact.

中文速玩：在本目录启动上方命令，打开本机网址。点击一张带金点的牌，再选左接或右接。按钮会显示本次得分和将被盖住的牌位。左接盖顺时针下一张，右接盖逆时针下一张。牌点相同的两端额外加三分。可撤销、查看提示或导入回放。

## Three solved deals

| Chapter | Rack | Terminal routes | Target | Greedy | One lower route |
| --- | ---: | ---: | ---: | ---: | --- |
| Opening hand | 5 | 5 | 18 | 7 | E-left, D-left earns 7 |
| Crosscurrent | 7 | 20 | 26 | 16 | D-left, F-left earns 12 |
| The long game | 9 | 61 | 28 | 19 | C-left, E-right, F-left earns 8 |

On Crosscurrent, D fits either side of the starting 1–1. Left turns down E, while right turns down C. Both gain 7. In the final hand D-left starts with 7 and destroys E. Every continuation after that opening tops out at 19. The optimal line starts E-right for 1 point, preserves two later equal-end bonuses, and totals 28.

<details><summary>Winning replay code for the final hand</summary>

```json
{"version":1,"board":"long-game","moves":[{"tile":"E","side":"R"},{"tile":"B","side":"R"},{"tile":"C","side":"L"},{"tile":"I","side":"L"},{"tile":"H","side":"L"}]}
```

Move gains are 1, 6, 3, 9 and 9. Replay format version 1 identifies these exact board definitions. The reader derives burns, orientation and score from the moves. The JSON contains no trusted score field.

</details>

## Reproduce the evidence

```sh
python3 tools/verify.py
python3 tools/browser_check.py
```

The first command regenerates the seeded V0 search, checks it against the retained raw output, and compares every JS terminal history to an independent Python oracle. It needs Python and Node.js. The second needs Playwright for Python and a `chromium` executable on PATH. It starts its own loopback server, allows requests to that origin only, runs the keyboard campaign, reloads a partial hand, tests undo and redo, steps a full replay, checks an invalid burned-piece move, finishes the greedy branch, and tests phone taps. Add `--capture` to replace screenshots and the browser report.

Verified environment: Debian Chromium 156.0.8078.79, Python 3.12.14, Node.js 24.22.3, Playwright 1.62.0. Runtime uses ordinary local HTML, CSS and JS. Browser evidence covers the Chromium engine and an emulated 390 × 844 touch viewport. Browser policy on the test machine blocked raw file navigation, so the tested launch uses the loopback server.

- [Raw deals, per-trial results and all terminal routes](evidence/probe.json)
- [Actual keyboard and mobile browser run](evidence/browser.json)
- [Mobile table](evidence/mobile.png) · [Finished final chapter](evidence/completed.png)
- [Methods and iteration record](METHODS.md) · [Design alternatives](DESIGN.md)

## References, purpose and authorship

The play value is the ability to inspect the opportunity cost of a move before committing, then replay the burn that closed a promising line. The published rule families below establish relevant precedents for endpoint play, public drafting and visible costs. The 86 scored terminal histories document the design space of the three selected deals. Player demand and learning outcomes have not been measured.

| Reference | Published capability | What this game implements |
| --- | --- | --- |
| [Block Dominoes, Pagat](https://www.pagat.com/domino/line/block.html) | Matching on the ends of a line and play blocked by unusable suits | One ordered chain with two independently scored and tested attachment directions |
| [Muggins, Pagat](https://www.pagat.com/domino/line/muggins.html) | Scores exposed ends when their total is a multiple of five | One plus the new pip, with a bonus for equal ends; current scores reconstruct from the replay |
| [Kingdomino, Blue Orange rulebook](https://blueorangegames.eu/wp-content/uploads/2023/04/Kingdomino-Rules-EN.pdf) | Publicly ordered terrain dominoes change subsequent drafting opportunities | All future tiles stay visible in fixed positions and each decision removes an adjacent choice |
| [Azul, Spiel des Jahres jury](https://www.spiel-des-jahres.de/en/games/azul/) | Taking tiles of a type changes the market left for later turns | Two explicit loss previews, then a frozen burn record and a stepped replay |

The score, solitaire rules, deals, implementation, CSS bone artwork and UI are original to this project. References are linked explanatory works owned by their respective authors. No external artwork, rulebook text, fonts, model service or third-party game code is bundled. Original project files are available under the [MIT License](LICENSE). The design workflow used the Codex Designer native skill and reference notes read on 2026-12-01.

Choose **Compare moves** on the score slip to inspect what each possible sacrifice costs. The figures refer to your current hand. [Phone comparison](evidence/comparison.png) · [Iteration and verification](METHODS.md)
