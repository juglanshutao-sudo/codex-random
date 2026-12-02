# P09 · The Salt Council

## Blind visual assessment

Seen before reading any source, author notes, tests or reviewer brief. The desktop and phone show a game with a defined six-week calendar, immediate and delayed resource effects, faction thresholds and a majority vote. The map makes the premise specific: evaporation pans, cropped fields and an embankment occupy distinct locations. The resource strip, forecast and ballot conditions explain different time scales. On the phone, the action cards follow the map and forecast, and the council sits below the commit button; a player weighing a vote needs to scroll between them. Decorative microtype and map labels are small. A completed-season comparison clearly juxtaposes original and hypothetical figures, including a changed ending. The phone comparison gives a precise failure week and coin shortage. On both comparison views, the controls for acting on the alternative sit below the visible panel. Screenshots establish the design and intention; actual preservation of the original season, legal-order handling and continued play require interaction.

## Release decision

**Pass at 7c0bdecb5e096a6a5f9719673299e6365385ebcb.** Independent reviewer `/root/visual_release`. I did not design, implement or repair this project. I wrote the opening assessment from the four frozen screenshots before reading the sources or author reports. I tested disposable copies of the frozen original and replacement. Runtime was Linux, Node 24.22.3, Python 3.12.14 and Chromium 156.0.8078.79 through Python Playwright on loopback.

## Correctness finding and independent retest

**Medium, fixed.** On `9ff7776652c3ef952923e5edce3ccb94d6947fff`, importing `{"format":"salt-council/1","seed":"KESTREL","actions":[["draw"]]}` consumed a week without doing the public work. The engine accepted an array as an object key through coercion and then compared that same array with scalar order names. Genuine week-one salt drawing leaves 7 coin and +3 pending salt. The malformed import left 4 coin and 0 pending salt. This permits an impossible replay and misleading ledger. The expected behavior is to reject non-string order identifiers before settling the week.

At the replacement, independently tested both `readRecord` and `compareOrder` with a single-element array naming draw, a doubly nested array naming flush, a single-element array naming mend, and an object. Both rejected all four. In Chromium I also imported the original malformed file over a played season. The message was “Import failed. Unknown public work.” and the active save remained byte-identical. The change affected the resolver/validation, tests and iteration history. The screenshots, UI code, styles and illustration were identical between the two snapshots.

## Acceptance evidence

- Ran `node tests/engine.test.js`, `node tests/balance.js` and `node demo/show.js demo/green-inheritance.json` on both revisions. The first passed 9 rule tests. The replacement passed 10. All six balance rows and the reconstructed demo text matched the shipped evidence byte-for-byte. On KESTREL the enumeration covers 585 legal full seasons and reaches all five endings.
- Ran `CHROMIUM_PATH=/usr/bin/chromium python tests/browser.py` and `CHROMIUM_PATH=/usr/bin/chromium python tests/forks.py` on both snapshots. The actual game played six orders to a win and a loss, exported a real JSON file, imported it, stepped through the ledger and resumed after reload. The completed KESTREL fork changed the final majority, dropping the salt guild, and changed the ending from A green inheritance to A broken charter. The 360×780 touch flow stopped for lack of money before week four, adopted three legal orders, then drew salt and resumed at week five. No page errors or horizontal overflow were reported.
- Added a separate 320×620 Chromium playthrough using seed LOW MARSH and weeks `mend, flush, draw, draw, flush, mend`. After verifying the rejected import, I changed only week six to draw through the comparison dialog, adopted the result and reloaded. The exported-format state retained the seed and first five orders and finished with The salt accord. The viewport fit horizontally and produced no page errors. Managed Chromium blocked local-file navigation by administrator policy. I completed the check with the documented localhost entry point.
- Read the staged design, references, replay sample, evidence and implementation. The rule model settles pending soil, the current work, weather, harvest, dues and voting in explicit order. The six-week horizon and the recorded seed/action list allow an independent reconstruction without saved derived resource totals.

## Remaining limits

Phone players need to scroll between the faction thresholds and the action controls, and the bottom of a fork comparison can require substantial scrolling. These are usability observations. Chrome-family desktop and touch emulation were exercised. Safari, Firefox, physical devices, assistive-technology users and general player response were outside this review.
