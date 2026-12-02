# P13 · Ninefold Dice Club

Reviewed immutable project `ninefold-dice--d87c50--p13` at commit `329e2f86bbace152dc44f971da078c8398da1395`. The five supplied PNGs were opened before the charter, README or implementation. Only the goal of drafting, keeping or redrawing, and viewing a replay was supplied to the observer.

## Blind visual read

| Image | What the screen communicated |
| --- | --- |
| Desktop draft | The green club banner and the four colored die cards establish the game. “Pick three dice in play order”, the plus buttons, ordered slots and disabled lock button make the first action clear. Each card shows its faces and its chance against Lapis. “Clockwise” in the rival brief requires knowing where the linear four-card order wraps. |
| Desktop cast | Garnet shows 2 and Lapis 7. “Behind · keeping loses” and “50% chance to win against 7” explain the choice between keeping 2 and paying one token; “41.7% starting win chance” is visibly attached to the duel heading. |
| Mobile draft | All four choices, order slots, redraw count and lock button fit at 390 × 844. Only the active rival's name remains in the route tracker. The hero crops the red and ochre dice at right, while the actual die choices remain fully visible. |
| Mobile cast | Both totals fit side by side and both buttons land below the odds. The Garnet face list wraps its final 10 to a separate line. The resulting rows place the two side labels and totals at different heights, slowing comparison. |
| Mobile result | The tour, table and duel totals are legible, and Watch replay is prominent. The Surveyor awards a win for 2 against 2, while two 1-against-1 entries lose. This screen gives no explanation of the different tie results. |

## Independent campaign and replay

I ran the archived HTML via a loopback HTTP server in Chromium 156.0.8078.79. In a 390 × 844 touch context, I read the face lists off the four cards and independently enumerated their 36 face pairs with half credit for ties. All 16 values in the Rules dialog matched. For each of nine live casts I recomputed the conditional redraw odds from the six visible player faces and the revealed rival face. All nine matched, including Garnet's three winning faces against Lapis's 7.

For the same campaign, open New tour with seed `TOUR-1`. Draft Garnet → Jade → Ochre at every table. Redraw on the first and third Courier duels and keep all others. Reload the first revealed cast before deciding. This produced 2/3 tables, 5/9 duels and zero remaining redraws. “Watch replay” reproduced all nine result descriptions in order. The downloaded JSON had 21 actions and reopened successfully in Scorecards. The separate bundled desktop-win and mobile-loss runs passed with no page errors or horizontal overflow.

Two issues reproduced at this commit:

1. In the finished scorecard, compare the ties against The Surveyor. Replay explicitly says which way the coin fell for each: the final card loses that explanation (`club.js`, function `ending`, line 97). Label tied rows “Won on coin” or “Lost on coin” so an exported screenshot also explains the result.
2. Open Watch replay from the finished game and inspect frames 1, 8 and 15. Each draft shows “Your order · 0/3”, three dashes and disabled choices. The next frame jumps straight to the first pair of dice. All three submitted orders are available in the downloaded JSON. The lineup can only be reconstructed across the three duels because `draft` sets the selection to an empty list during playback (`club.js`, line 68). Show the committed order on the replayed draft or on the first cast of each table.

Reproduction commands from the archived project were `node tests/check.cjs /tmp/blind-ninefold`, `python tests/odds.py`, and `python tests/browser.py /tmp/review-329e2/builtin`. I separately exercised the interface using the sequence above. Touch behavior was measured in Chromium emulation.
