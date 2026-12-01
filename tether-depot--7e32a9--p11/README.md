# Tether Depot · 绳径仓

Push crates onto loading marks without running out of anchored cable. Two trips to the same tile can leave different cable routes. Five original bays go from a single push to a double delivery around a pillar.

In this directory run `python -m http.server 8091 --bind 127.0.0.1` and open `http://127.0.0.1:8091`. Move with arrows, WASD, or touch. **Hint** suggests the first move of a shortest solution. **Replay** accepts a plain move string for the selected bay or a share code such as `TD1:entry-shed:R`, which selects the encoded bay after all moves validate. Invalid input leaves the current run intact. Live play and replay both accept up to 10,000 moves. At the limit, share the run, undo, or reset. Cleared bays persist in browser storage.

The rope follows a path from the anchor. Reversing cancels the last edge. Three successive sides of a free square reduce to the fourth side. Cable can pass over crates. This discrete rule shortens routes locally. It does not optimize over an entire winding class.

| Bay | Shortest solution | Minimum cable |
| --- | --- | --- |
| Entry Shed | 1 | 1 |
| Turning Bay | 4 | 4 |
| Pillar Ring | 16 | 6 |
| Double Intake | 12 | 6 |
| Return Freight | 36 | 8 |

The solver enumerates crate positions and full rope paths. The tests replay each winning trace and exhaust all reachable states at one cable length below each shipped budget. If a move is blocked, both the crates and rope stay put.

## Verification

- `node --test core.test.cjs` checks clear-square reduction, winding, reverse orbit, atomic blocked pushes and all five boards.
- `python browser_test.py` uses Playwright and system Chromium to operate keyboard and touch controls, win and change bays, request a hint, undo, reject an invalid replay, load a valid replay and recover achievements after reload. [Desktop](evidence/desktop.png) · [Mobile](evidence/mobile.png)

## References

- PuzzleScript describes the order of push attempts and movement. Here a push commits only after the cable also passes its budget check. Read the rule examples. [Rules 101](https://www.puzzlescript.net/Documentation/rules101.html)
- Red Blob Games walks through unweighted breadth-first search. Here each search node carries the rope route because equal endpoints do not imply equal cable states. [Introduction to A*](https://www.redblobgames.com/pathfinding/a-star/introduction.html)
- JSoko explains irreversible pushes and the all-boxes-at-target condition. Here a step can also fail because of how the cable reached the current tile. Read the written rules. [The Sokoban Game](https://jsokoapplet.sourceforge.io/sokoban/the-sokoban-game.html)

The puzzles, rule implementation and board art are original to this project. There are no runtime dependencies or bundled third-party assets.
