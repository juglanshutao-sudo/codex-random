# P09 independent retest · PASS

Project `20261201-3b56c536-P09` · Reviewer `/root/review_creative` · Commit `715604ebd399dfabb9732cadd137c14b8f400fdf`. No open findings.

I viewed the supplied comparison screenshot before opening the changed source. The final score, cost of choosing each alternative, immediate gain and sacrificed letter are visible in separate columns. The two points columns can be distinguished by the brief explanation.

I then used Chromium 156.0.8078.79 against a local server and played every chapter to completion with both keyboard controls at 1280 pixels and actual emulated touchscreen taps at 320 pixels. Before each move, I opened Compare moves, read every table cell and matched it against all terminal continuations for that exact hand in my independent circular-list enumeration. The 24 sheets covered every decision on the three optimal routes twice. The columns matched the legal moves, sacrifices, immediate gains, optimal final totals and losses. Opening and closing the sheet preserved the score and ledger and restored focus to its invoking button.

The 320 px dialog occupied 280 CSS pixels and all columns were visible without horizontal overflow. At the start of chapter three E-right scored +1 immediately, finished at 28 and lost zero. D-left scored +7 immediately, finished at 19 and lost nine. After playing E-right the alternatives and losses updated. The campaign reached 18/26/28 in each viewport. Replays, undo/redo, persistence and rejection of a burned tile still worked. Both browser runs had zero unhandled page errors. Chromium emulation defines the mobile coverage.

The project was extracted into a new empty directory from the pinned Git archive. From `/tmp/creative-7156-v2/projects/domino-scorebook--3b56c536--p09` I ran the following.

```sh
python3 tools/verify.py
python3 /workspace/scratch/reviews/P09/review_creative/715604eb-check.py
```

Both exited 0. The independent script, every branch table and geometry measurement are in `715604eb-check.py` and `715604eb-check.txt`. The project's verifier output is in `715604eb-verify.txt`.
