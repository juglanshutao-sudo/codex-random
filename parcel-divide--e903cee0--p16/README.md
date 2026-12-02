# Parcel Divide · 果园分地

Draw a straight boundary through an illustrated orchard, then watch the mill take a side at its own secret prices. On the next turn the mill cuts and you choose. Three short contracts reward different approaches to the remaining land.

![Opening survey of Bramble Acre](evidence/desktop.png)

## Play

From this directory run `python3 -m http.server 8766 --bind 127.0.0.1`, then open **http://127.0.0.1:8766/**. The browser game has no build step, package dependencies, account, remote requests or external fonts. Modern Chromium was exercised. Keyboard users can Tab between controls and use Enter or Space. Escape closes the rules and orchard menu.

Select **Vertical** or **Horizontal**, then move the line with **− / +** or tap the active field near a seam. A and B show their values to you. When the mill cuts, select a parcel and bank it. The chooser owns every tree on that side and becomes the next cutter of the land left over. After the last cut, or if only one tree remains, the last cutter banks the remainder. Meet your contract target. Each player scores using their own tariff, so the mill's total is informative and the difference between totals does not determine victory.

| Orchard | First role | Maximum cuts | Target |
|---|---|---:|---:|
| Bramble Acre | Cut | 3 | 15 |
| Perry Bank | Choose | 4 | 40 |
| Quince Rise | Cut | 4 | 21 |

Open **Orchards** to change contracts and return to unfinished play. The game automatically stores each chapter's move history, current boundary or selection and best completed route in browser local storage for this origin. After settlement the mill reveals its prices. Choose **Watch recorded turns** to step through this attempt, or **Start a new attempt** to play again. In a settled replay, **Compare decisions** overlays each possible cut or pick, shows which parcel gets banked, and calculates the best attainable final score for that choice. A replay of a still-active contract preserves the mill’s hidden tariff. Start from the same host and port to recover a prior session. The campaign's three tariffs and orchard layouts are fixed, so learning the mill's tastes is part of repeat play.

## How the mill decides

The mill maximizes the minimum number of its own points that any future sequence of human responses permits. For each legal straight cut the solver enumerates both pieces the chooser could bank. A terminal node awards the leftover to the cutter. Every other node adds the chooser's immediate award to the value of the remaining rectangle with roles switched. The actor maximizes when it is the tariff owner and minimizes otherwise. The finite horizon or strictly smaller remainder guarantees termination. Induction from the terminal payoffs proves each backed-up value is the exact security value for that tariff. The mill reads only its own prices. Ties use vertical before horizontal, ascending line, then A before B. This criterion does not predict a human's private utility.

## A worked study

On Bramble Acre, cutting between columns B and C can produce a 21-point finish. Cutting between A and B instead lets the mill bank twelve trees worth 32 points to it. Even with the best later moves, you can finish on only 11. At a later chooser turn, banking B instead of A can change the best finish from 21 to 18. The study enumerates every subsequent human decision against the fixed rival, including early settlement, and keeps the original attempt intact.

## Reproduce the checks

- `node tests/oracle.cjs` checks the production recurrence against an independently implemented exhaustive cell-list oracle and enumerates human routes on all campaign levels.
- `node tests/study-oracle.cjs` independently reconstructs the mill with point sets, enumerates human paths to settlement, and compares every replay-study ceiling on all three orchards.
- `node tests/routes.cjs` prints reproducible lowest- and highest-scoring routes against the actual rival.
- `python tests/browser.py` starts a local test server and drives an installed Chromium via Python Playwright. Install the test harness with `python -m pip install playwright` if needed. Set `CHROMIUM` to a binary path if it is unavailable as `chromium`. The script refreshes screenshots and its JSON evidence.

The human campaign routes attained 2–21, 32–45 and 3–24 points respectively. The browser checks cover both roles, settlement, failed contracts, replay, reload, damaged saved data, unavailable storage, keyboard control and small-screen touch. See [browser results](evidence/browser.json), [solver outcomes](evidence/v0-oracle.jsonl), [design decisions](docs/design.md), [reference comparison](docs/references.md), [iteration records](docs/iterations/) and [phone rendering](evidence/mobile.png). The SVG landscape, four fruit drawings and survey mark are original project assets. Source comparison was document-based. Independent V1 review is in [REVIEW.md](REVIEW.md). The revised [first phone screen](evidence/mobile-first-screen.png) and [replay study](evidence/study.png) show the changes. Campaign balance has been enumerated against the implemented rival and has not been tested with a human-player panel.
