# Orbit Parcel independent final review

2026-12-03 UTC. Reviewer /root/visual. Accepted for the four bundled puzzles on commit f3fe6a95afa918400ce3823dc95754bc0ecea9d4. The extracted project came from `python /tmp/f3-freeze.py f3fe6a95afa918400ce3823dc95754bc0ecea9d4 P10`.

I first opened the final desktop and mobile PNGs. Both place the two highlighted live-board squares above or beside the hypothesis, show the hypothetical D region with diagonal stripes, and distinguish its blocking cells with dashed borders. The narrow screenshot stacks the diagram with its textual coordinates and legend legibly.

I used a separate Playwright driver (`python /tmp/f3-visual-final10.py P10 <freeze-dir>`) at 1280 × 900 and touch-emulated 320 × 720. On both, opening a hint then clicking invalid A1 with the initial A tool cleared Apply, the outlines and the proof area while showing the out-of-bounds reason. All four puzzles accepted their submissions and restored the accepted state after reload.

The driver read initial seeds, letters, hypothetical steps and marker classes from the rendered page. It computed rotation centers from seed extents, checked every displayed forced intermediate placement against the independently computed legal candidates, then flood-filled traversable cells and recomputed all neighboring walls. On both sizes all six earlier exclusions were checkable:

| Puzzle and excluded core | Recomputed contradiction |
| --- | --- |
| 潮汐锁, A1→D | A1 separated from C3 by A3, B1, B2 and the board edge |
| 潮汐锁, A1→E | E4 has no possible owner after forced pair B4/A2 |
| 潮汐锁, A2→D | A2 separated from C3 by A1, A3, B2 |
| 天平动, A1→A | F3 separated from D3 by E3, F2, F4 |
| 天平动, B1→F | B1 separated from D3 by A1, B2, C1 |
| 掩星带, F1→H | F1 separated from E3 by E1, F2 |

Each independently opened evidence link preserved the live board and reproduced its displayed conclusion. Six newly printed desktop proof PDFs reopened as one A4 page each with searchable hypothesis and contradiction. The fourth puzzle’s paper and answer reopened as two pages with 36 solved cells. A malformed proof URL showed an invalid-state message with printing unavailable. No uncaught browser errors. Separate `node tools/verify.js` and `node tools/check-proofs.js` runs reproduced one solution per board, 5/6/11/10 paired steps and six exclusions.

Scope is the bundled boards, the six encountered non-local exclusions, Chromium desktop and emulated touch, and PDF output. Physical printing, other browsers and arbitrarily generated larger boards were outside these checks.
