# Independent play and paper review

Reviewed commit `4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a` on Linux Python 3.12. Reviewer `/root` was batch coordinator and did not implement this game.

## Paper edition

Opened the rendered 796 × 1126 field image before reading the author’s rules. The ordered strips, clear older-to-younger arrow, two tariff tables and dark well labels make the board playable with pencil. The paper says to write both letters but does not say whether an empty row between deposits interrupts an adjacent scoring contact; the printable instructions should state to ignore blank and crossed-out cells. E.g. marks at rows 2 and 6 in the same well can score consecutively. The player should be able to settle this from the sheet alone.

## Complete flow and counterexample

Executed `python3 -B verify.py`, reproduced the three example transcripts and checked the separate paper score ledger over 128 games. Replayed turn 5 of seed 29 (two strips used; Amber archive RC=3 and RS=1, Blue SR=1). I examined the legality transitions, closing turns, record validation and two-ply recommendation code. I then independently enumerated legal continuations to terminal score on small end positions.

On seed 29, replay the following legal turns in order:

    flip B, core A, core B, flip C, core E, flip C, flip B, lay A, flip B, flip B

Amber is to act, with one public strip remaining. V1 recommends lay A. Against optimal continuation this yields an Amber margin of 4. Either lay D or flip A guarantees 6. A player asking for a hint in a small fully solvable closing position should receive a sound recommendation. Deepen the opponent/hint for a bounded, explicitly stated endgame horizon and test against an independently written terminal search, including this position. No claim about human tournament balance or physical print was verified. Awaiting retest.
