# Postern Pulse

Three postal contracts, one five-station sorting floor. Send orange letters east for timed collections and send a spare to intercept a pale return coming west. Both sides move on the same pulse. One relay can redirect both. The final contract rewards a letter that crosses a return **between** two stations.

![Gull Harbour after two dispatches](evidence/desktop.png)

## Open the dispatch desk

Run this from the project directory using Python 3. Then open [the local game](http://localhost:8000/) in a modern browser.

```sh
python -m http.server 8000 --bind 127.0.0.1
```

The static game has no packages, account, build step, external assets or external network requirements. The browser saves each route’s tape and completion badge in local storage for the current origin. Use the same port to resume. If browser storage is unavailable, the desk still works for the current session. Managed Chromium blocked direct file URLs during validation, so the verified launch path is loopback HTTP.

## Play

Select a dispatch slot or **Hold**, set the relay, then press **Advance pulse**. A letter sent on pulse 01 occupies station 01 that pulse and can collect on pulse 06. The manifest lists the required destination and exact collection pulse. A scheduled return enters from the right on its listed pulse. Each orange or pale letter moves one column per turn. A letter departing the center station follows the selected relay direction, clamped to the three playable lanes. A shared edge cancels its opposing pair at mid-pulse. Remaining opposing pairs ending in one cell cancel on arrival. A return that exits the floor earns no interception.

A timely letter earns 3¢ and each interception earns 1¢. Fulfill both collections and the interception quota by the final pulse. The atlas opens any route, remembers previous progress and retains completion badges across restarts. **Review tape** shows prior states; **Play from here** lets you choose a different continuation after confirming the suffix replacement. **Undo pulse** refunds that turn's dispatch. **Preview paths** projects the currently selected actions without advancing. Hints are optional.

Tab and Enter operate all buttons. The 1, 2 and 3 keys select A, B and C, 0 holds dispatch, and Q, W and E select lift, straight and drop. Motion follows an explicit pulse; reduced-motion mode displays the resolved positions. Route identity, direction, windows and collisions also have text equivalents.

## Reproduce the checks

Node.js 18 or later runs the deterministic engine suite, including all three hand-solved tapes. The suite prints the actions and event traces as JSON. No npm install is required.

```sh
node tests/rules.cjs
```

The optional browser test needs Python, Playwright and a Chromium binary. It starts its own loopback server. Set the optional `CHROMIUM` environment variable to select a specific installed browser. With the Playwright-managed browser, use these commands.

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py
```

The recorded environment used Node 24.22.3, Python 3.12, Playwright 1.62.0 and Chromium 156.0.8078.79. The browser validation completed all three contracts through desktop controls and emulated touch. It also tested failed contracts, switching routes, restore on reload, branching, undo, replay, reset, and interaction with the network disconnected after load. Hardware touch interaction and human difficulty ratings remain unmeasured.

## Development evidence

| Stage | Question and change | Result and remaining gap |
|---|---|---|
| V0 | Implement integer movement and compare cell impacts with a head-on edge swap. Work out routes by counting travel time from launch to collection. | The harbour trace intercepts in B2 on pulse 04. The midnight trace intercepts between stations 02 and 03 on pulses 04 and 06. This proves these examples, not the uniqueness of their solutions. |
| V1 | Add stock, timed scoring, directed relays, a three-contract campaign and persisted command tapes. Wire the rules into keyboard and touch controls. | The same tapes earn 7¢, 7¢ and 8¢. Holding every turn loses all three. Keeping the relay straight fails the hill and midnight contracts. Saved commands replay into the same states. |
| V2 | A desktop screenshot review found the hint link’s diagonal arrow rendered as a missing glyph. Replace it with a locally drawn path. | Fresh browser captures verify the hint link. Independent functional sign-off is tracked by the batch coordinator. |
| V3 | Close the gap between an announced return and an explainable counter. Add a pulse brief that pairs the current departure with its reachable collection; animate both letters meeting at an edge or a shared cell; retain a collision marker and the ledger coordinate when motion ends. | At midnight pulse 04 the two letters meet on the C2–C3 edge. Their physical impact, forecast and recorded event use the same integer engine. The preview covers one pulse. Longer plans still require the player to count future traffic. |

The [architecture and art-direction record](DESIGN.md) includes four alternatives, the three reference works read, and how the prototype differs from them. The [solved tapes and traces](evidence/solutions.json) contain spoilers. [Browser observations](evidence/browser-results.json), [mobile play](evidence/mobile.png) and the [edge interception](evidence/desktop-intercept.png) show actual runs.

The P09 project owner produced the original static HTML, CSS, JavaScript, handwritten rules, three authored contracts and SVG artwork for this repository. The system fonts are supplied by the viewer’s device. No third-party code, fonts, game screenshots, datasets or licensed reference artwork are bundled. The three developer/publisher pages are design references. There is no claim of a commercial game playtest, generated-level solver or user study.

This project has no separate software or artwork license declaration.
