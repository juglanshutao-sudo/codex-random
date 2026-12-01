# Development record

## V0 · distinguish approach from withdrawal in original endgames

Proposed an offline game and tested the highest-risk claim before building its interface. Enumerated capture relays including each legal stopping point, considered constrained sparse positions, and selected two where the same opening step requires opposite capture modes. The fork has six legal complete turns with a sole one-turn clear of length three. Crosscurrent has thirteen and a sole clear of length five. Rejected branches retain Basalt stones. Run `node spike.cjs`. [V0 output](../evidence/v0.txt) · [Charter](charter.md)

## V1 · full game, studies, board history and rules

Implemented Fanorona-tsivy on 45 intersections, forced capture, quiet slides, contiguous line capture, optional continuation, visited-point and last-direction restrictions. The full game’s computer evaluates a bounded set of own turns against the opponent’s replies. Added an inspectable snapshot after every step, including the individual steps of a computer relay. Authored both studies as one-turn challenges. All assets are rendered locally.

`node verify.cjs` checks independent published diagram examples, opening shape, weak/strong intersections, quiet slides, forced captures, history, optional stopping, and concrete opponent choice. `python3 -B oracle.py` independently enumerates capture trees in a coordinate-set representation and verifies each study’s sole clear. `python3 -B browser_check.py --capture` completed both studies, a full game of 29 steps against the computer, complete stepwise review, a voluntary stop, and desktop/phone controls. Browser positions and outcomes are in [the transcript](../evidence/browser-run.json).

Desktop inspection at 1280 × 900 showed counters centered on the intersections, legal destinations and the side panel’s rival capture lines. The first 390 × 844 capture showed that the title squeezed the board selector into a narrow slice. Moved that selector onto the upper mobile row and increased the board’s coordinate type on small screens; rechecked the screenshot and control width. [Desktop](../evidence/desktop.png) · [Mobile](../evidence/mobile.png)

Open limits include deterministic two-ply opposition, in-memory history and the stated edition-specific adjudication rules. The complete game has not been solved by this project. Independent V2 review and subsequent V3 decisions belong in the next stage.
