# Independent V3 verification

Reviewer /root/winding, 2026-12-02 UTC. Reviewed the immutable prefix-post--4e0021--p09 subtree at 01bfe6cac63964937a99f0b4deb35ef11174d8bb in /tmp/p09-v3-final-OdCw0h.

## Screenshot observations before reading the V3 implementation

I opened all six retained screenshots. The first shift is now visible on the dispatch panel in the 390px layout; cards show remaining personal turns and the final shift. The forecast makes the immediate cost of holding 01 legible, names the rival reply, and contrasts the two possible return receipts. At the pictured opening its arithmetic is 18−21+12=9 and 14−21+19=12. The treatment fits the 390px capture and preserves a visible close button. The replay lets the player examine office 3, shift 4/12, with both scores and the ownership of each terminal. I then proceeded to actual interaction tests to check keyboard order, pointer coverage, the long seed, deadline semantics, both forecast branches, and the paired comparison.

## Four prior findings

I reran the shipped UI regression and my own independent keyboard, pointer, touch and replay script at 1280×900, 390×844 and 320×568. Environment: Chromium 156.0.8078.79, Playwright for Python, Python 3.12.14, Node v24.22.3 on Linux. The browser instances served fresh local copies on separate ephemeral loopback ports.

| V1 reproduction | V3 observation |
|---|---|
| Create an edition with 64 uppercase W characters | The archive preserves all 64 characters. Page scroll widths were 1280, 390 and 320 respectively. |
| Start at Rules & scoring, press Tab through the panels | The first desktop stop is a route; the first mobile stop is an order. Traversal completed both panels in their visual order at all three sizes. |
| Select East order 2, then activate the center of West route 0 | Circle/rectangle group center hit-testing succeeded at each size. A real mouse click or touch tap produced the wrong-district feedback immediately. |
| Check the order counter and last playable shift, then undo | With seed LATE and eight recorded passes, the dispatch panel said SHIFT 9/10 · 4 OPEN. All four active cards said Last chance. One ended on shift 9, three on shift 10 when only the rival could still act. Passing closed the office, undo restored every deadline and the shift counter. |

The shipped desktop/mobile campaign test completed ten human decisions at each size, then exported, imported and replayed the tour with zero browser exceptions. All six newly rendered desktop/mobile opening, forecast and replay screenshots matched every RGB pixel in their archived counterparts. I compared the retained and fresh PNGs with Pillow ImageChops.difference.

## Reservation forecast and policy experiment

For BRACKEN-17, order 3 on terminal 0, I used the live dialog to select Direct on one timeline and Branch & hold on another. Selecting the service kept the score at zero. I dispatched, verified Mara's actual +21 on 10, and manually played the forecasted return on each timeline. For direct I selected order 5 on 110; for branch I selected order 1 on the reserved 01. Replay at shift three showed 30–21 and 33–21 respectively, agreeing with the +9 and +12 projected leads. All three viewport sizes produced these results. The forecast's client and scroll widths agreed, including 278 CSS pixels of content width at the 320px viewport. The shipped forecast test also confirmed early office close and unavailable choices. The text identifies the returning player's greedy policy and the three-shift limit.

I reran the shipped seat comparison and inspected its sign convention. I then replayed every one of the 720 games with a separate exhaustive, unpruned finite-horizon minimax implementation. It uses the public legal-move, transition and receipt functions and the stated immediate-payoff/action-key tie order. It never calls the product's choose or forecast. All 360 unique seat-pair rows in the raw CSV agreed exactly with both independently selected games. After conversion of A's second-seat margin to the opener's perspective, the counts were 465 first-seat wins, 22 draws and 233 first-seat losses. The three depth pairs' first-seat margin sums were 1,786, 2,232 and 2,230 across 240 games each. Those yield the reported means 7.44, 9.30 and 9.29. These are deterministic outcomes on the stated seeds, office forms and policies. Human difficulty and optimal-play balance remain outside this evidence.

## Commands and disposition

```sh
git -C /workspace/heliograph archive 01bfe6cac63964937a99f0b4deb35ef11174d8bb:prefix-post--4e0021--p09 | tar -x -C /tmp/p09-v3-final-OdCw0h
cd /tmp/p09-v3-final-OdCw0h
python tests/spike.py
node tests/model.cjs
node tests/forecast.cjs
node tests/seat-study.cjs
node independent_seats.cjs
python tests/review_ui.py
python -u independent_forecast.py
cd /tmp/p09-v3-render-I7x6ns
python tests/browser.py
```

The second directory was a clean copy for the screenshot-writing test. The two independent scripts were temporary reviewer tools. The spike rechecked 36 toy states and the model rechecked 816 positions across 36 seeded campaigns. All four prior findings are closed on this revision. Accept V3 for the campaign, forecast and stated finite policy comparison.
