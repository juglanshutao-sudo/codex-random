# Latch Garden

A six-chamber puzzle game for players who enjoy planning a route and then improving it. Guide the lantern keeper to a moonflower. Every visit to a pressure plate flips all gates in its family. Some gates begin open, so opening a shortcut can also close the way home.

![First Bloom on a desktop](evidence/desktop.png)

## Play offline

From this directory start the local static server and open the address it prints on port 8080. Python 3 suffices. The game uses five local HTML, CSS, and JavaScript files. It loads no web fonts, images, APIs, or package dependencies.

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

Open `http://127.0.0.1:8080/`. Use the same browser and address to return to a saved game. The game saves the current chamber and route, completed chambers and personal-best routes in local storage. Starting a different chamber starts a fresh walk there. Storage-disabled browsers can play through in one session.

- Press an arrow or WASD to move one stone. On a phone, tap a neighboring stone or one of the four direction buttons. Holding a key counts once per press.
- Enter a flower-marked plate to flip that family. A gap between two stakes is an open gate. You can cross it from any direction. Entering an obstructed tile costs zero steps.
- Press Z or choose **Undo** to reverse the keeper and the gate states together. R or **Restart** restarts the current chamber. Previously earned clear records persist.
- Reach the pale flower to see the current step count and personal best. Choose **Next chamber** to continue. Open **Garden index** to replay a cleared chamber. The **Field guide** shows the three family marks.

[Mobile play](evidence/mobile.png) · [Fourth chamber](evidence/desktop-briar.png) · [Final result](evidence/all-bloom.png) · [Design and references](docs/design.md) · [Rounds](docs/rounds.md)

## Reproduce a walk

For a short demo, begin *First Bloom*. Press **left, up, up, left**. The rose plate retracts the gate next to the moonflower. Press **Z**, observe that the gate rises again, then **left** to return to the plate. From there, **up, right, up, right, right, down, down, right, right, right** reaches the flower in 14 counted steps. The [solution file](evidence/solutions.json) contains paths for all six chambers, where `U D L R` stand for the four directions.

## Check the puzzles and interface

```sh
python3 checks/solve.py
python3 checks/depth.py
python3 checks/browser.py --out /tmp/latch-garden-browser
python3 checks/offline.py
```

The first two commands use Python’s standard library. `solve.py` reads the level data without importing the JavaScript movement rules. It exhaustively explores reachable coordinate and open-group pairs, ending each walk at the flower. `depth.py` counts minimum plate entries and checks whether a solution survives disabling each plate family or forbidding repeat plate entry.

| Chamber | Shortest walk | Distance with gates removed | Fewest plate entries |
| --- | ---: | ---: | ---: |
| First Bloom | 14 | 6 | 1 |
| Divided Bed | 26 | 4 | 1 |
| Iris Walk | 29 | 11 | 2 |
| Briar Knot | 29 | 9 | 3 |
| Reed Hollow | 33 | 5 | 4 |
| Night Orchard | 31 | 5 | 5 |

The last two commands use Python Playwright and Chromium. Set `CHROMIUM` to the executable path when it differs from `/usr/bin/chromium`. Measured with Python 3.12.14, Playwright 1.62.0 and Chromium 156.0.8078.79. The browser check hosts the game at a nested path, presses the calculated moves on the real page, tests touch, checks persistence after reload, captures screenshots and writes JSON. The offline check admits only loopback assets on launch and disconnects the browser before the first move. Managed Chromium blocks direct `file://` navigation. Local HTTP is the verified launch method. [Browser run](evidence/browser.json) · [Disconnected run](evidence/offline.json) · [Depth run](evidence/depth.json)

## Origins

The JavaScript game, six chamber layouts, user interface, pixel sprites, procedural landscape, crest and test scripts were made for this project. The layout author used hand-drawn footprints and a seeded bounded search for later plate placements. Browser fonts come from the player’s system. The comparison games are credited in the design notes. Their code, media and fonts are not included. No separate redistribution license is declared here.
