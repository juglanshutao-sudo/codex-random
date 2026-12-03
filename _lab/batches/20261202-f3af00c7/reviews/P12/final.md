# Third or Fourth independent final review

2026-12-03 UTC. Reviewer /root/visual. Accepted on immutable commit f6c7c31f40e4325afcc7d9006148d58122bdc2ed, extracted with `python /tmp/f3-freeze.py f6c7c31f40e4325afcc7d9006148d58122bdc2ed P12`.

First I opened the four supplied review PNGs. On desktop the response sheet isolates the hypothetical position, identifies who moved and retains the live exercise behind it. The mobile sheet fits one board and distinguishes the simultaneous lines with dotted and solid outlines. The four-only capture visibly separates a white game win from D3’s failed exercise goal. The B4 capture offers a coordinate sequence leading to white’s win. At 320 px the English masthead wraps to two lines; the controls and grid remain usable.

## Direct independent runs

I ran `python /tmp/f3-visual-final12.py P12 <freeze-dir>` and `python /tmp/f3-visual-P12.py P12 <freeze-dir>` against a local server in Chromium. For each B4 reply I independently enumerated straight runs by fixed row, column and row+column, searched legal continuations in Python without loading the game engine, and compared the minimax scores and distances, intermediate DOM board colors and terminal markers. All legal replies were present. The final column is from the perspective of the first mover, black, with distance counted from white’s reply.

| White reply | Checked continuation from the opening black B4 | Outcome and distance |
| --- | --- | --- |
| C2 | B4 C2 | Black wins, 1 |
| C4 | B4 C4 D1 C2 | Black loses, 3 |
| D1 | B4 D1 | Black wins, 1 |
| D3 | B4 D3 | Black wins, 1 |
| E3 | B4 E3 D3 C4 C2 | Black loses, 4 |

The sheet selected C4 as an optimal refutation. Stepping through each preview produced the correct board at every ply; Escape returned to the live B4 variation. Playing B4 C2 in the live game gave black a real win by white’s self-trap while B4 still read “首手未达目标”. Both persisted after reload. On the keyboard-only winning route C4 E3 D3, focus moved to legal D1 and B4, then to the replay Back button after black's win. Enter on Back returned to ply 2/3.

At 320 × 720 I tapped both immediate white winning moves in the cross-axis study. D3 was graded unsuccessful and labeled “四连取胜”, showing B3–C3–D3–E3. C2 was graded successful, labeled “三四同成 · 四连优先”, and showed both C1–C2–C3–C4 and D1–C2–B3. Each terminal sheet disabled further replies, highlighted exactly four winning cells and respectively zero or three short-line cells. The modal measured 282 × 567 CSS pixels and fit fully on-screen with zero document overflow.

All four browser-downloaded certificate files reopened in the separate checker: 127, 265, 450 and 12 edges, totaling 854. Four played variations reached the expected win, self-trap, draw and simultaneous-line win, survived back/forward/reload, and rejected further placement at terminal nodes. Duplicate, out-of-board and impossible-cursor records preserved the live position; valid import/export retained its cursor. No uncaught browser errors. Separate shipped `node tools/test.cjs` and `python tools/check.py` runs passed.

Scope covers the four fixed exercises, every reply following study 1’s B4, local two-player records, and Chromium desktop and emulated touch. Other browsers, physical phones and human learning outcomes were outside this review.
