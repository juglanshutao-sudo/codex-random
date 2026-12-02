# P09 · Domino Scorebook

Independent reviewer `/root/review_creative` · Project `20261201-3b56c536-P09` · commit `f9f1ce7e8a79fec66586604dd17ba6ad17a8c7a0` · **PASS. No release-blocking findings.**

## Play and evidence

I inspected desktop, mobile and completed screens before reading the brief or implementation. The original impressions are in `blind.md`. Both forecast buttons associate a direction with a victim and a point value. A player can inspect how five moves built a 28-point route in the final ledger. At an emulated width of 320 CSS pixels the score slip requires vertical scrolling and the six-bone final chain scrolls inside a 106-pixel container. The page itself fit the viewport and every winning move remained operable with touch.

I transcribed the three racks into a separate Python search and enumerated terminal plays by deleting the played and sacrificed positions from a circular list. The browser was a separate consumer of its output. At 1280 px I used keyboard selection and placement. At 320 px I tapped both controls. I inspected each proposed burned letter and score, then executed each play. I advanced and backed up through replay, tested undo/redo, injected an already burned move through the Replay desk and reloaded persisted scores. Neither viewport reported a JS exception. Chapter two offered D-left +7 burning E or D-right +7 burning C.

| Chapter | Terminal routes | Lowest score | Best score | Independently played route |
| --- | ---: | ---: | ---: | --- |
| Opening hand | 5 | 7 | 18 | ER, AL, CL |
| Crosscurrent | 20 | 12 | 26 | GR, AR, DL, CR |
| The long game | 61 | 8 | 28 | ER, CL, BR, IL, HR |

The final chapter's largest immediate gain is 7. Its best possible completion after that opening is 19. Opening with just 1 keeps 28 reachable. This substantiates the delayed-reward design beyond one greedy tie-breaking policy.

## Reproduction

Linux, CPython 3.12.14, Node 24.22.3, Chromium 156.0.8078.79, Python Playwright. `check.py` runs a private loopback server and operates the actual browser entry point. Exact verifier and independent commands follow. Raw outputs are `verifier.txt` and `independent.txt`; the reproduction script is retained alongside them.

```sh
mkdir -p /tmp/creative-audit-96
git -C /workspace/20261201-3b56c536 archive f9f1ce7e8a79fec66586604dd17ba6ad17a8c7a0 projects/domino-scorebook--3b56c536--p09 projects/pinch-recorder--3b56c536--p10 projects/salt-negative--3b56c536--p11 _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/creative-audit-96
cd /tmp/creative-audit-96/projects/domino-scorebook--3b56c536--p09
python3 tools/verify.py
python3 /workspace/scratch/reviews/P09/review_creative/check.py
```

## Demand and source boundaries

Solitaire strategy players receive three short, exhaustively solvable hands. Public matching and opportunity cost have precedents in published commercial and traditional games. Replayability and willingness to pay beyond these three hands were not measured.

- Pagat documents the two-ended train and a blocked hand. [Block Dominoes](https://www.pagat.com/domino/line/block.html)
- Pagat's Muggins scores the sum of the newly exposed ends in multiples of five. This project's rule instead computes the new pip and an equal-end bonus. [Muggins](https://www.pagat.com/domino/line/muggins.html)
- The publisher's rules describe a public ordered market whose draft choices determine next-round order. [Kingdomino rules](https://blueorangegames.eu/wp-content/uploads/2023/04/Kingdomino-Rules-EN.pdf)
- The jury describes removal of all tiles of one type from a factory. That demonstrates a visible opportunity cost; the P09 ring implements a different cost. [Azul](https://www.spiel-des-jahres.de/en/games/azul/)

All four sources were opened independently during review. The test covers Chromium desktop and emulated touch. Physical devices, assistive-technology usability and longitudinal player learning remain unmeasured.
