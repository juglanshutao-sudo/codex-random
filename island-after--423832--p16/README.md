# Island After

Slide your beacon, then flood an open square on a straight line from its landing place. Each turn redraws the coastline. The first player unable to slide loses.

[Open the offline game](offline.html) · [Desktop chart](evidence/desktop.png) · [Touch chart](evidence/mobile.png) · [Endgame study](evidence/endgame.png)

## Play

Double-click **offline.html** in a current Chrome, Firefox, Safari or Edge browser. The self-contained page embeds the same art, rules and interface as the modular version. To serve the modular source, run `python -m http.server 8000` from this directory and open `http://localhost:8000/`.

The opening chart is Twin Shoals. Select any marked square to slide Coral from B3, then a cross to seal a square. Both actions travel along an unobstructed row, column or diagonal. A seal may land on or pass through the square you vacated. Tide replies automatically in solo mode. New game offers three authored charts, a repeatable symmetric seeded chart, three guided endgames, and local pass-and-play. The studies always pair you with the navigator.

Use **Tab** to focus the board, **arrow keys** to explore and **Enter** or **Space** to choose. **Escape** lets you reconsider a slide. Touch players can tap each destination directly. Show on chart colours reachable empty cells. Shared means both beacons can reach a cell by a sequence of slides with the opposing beacon held fixed. Connected islands count diagonal connections. Reachable area describes the position and does not itself decide the result.

## Replay

The move log stores both parts of every turn. Use its arrows to review an earlier position, or **Live** to resume. The browser saves the game, pending slide and review position locally when storage is available. **Record file → Save JSON** exports a portable game. Opening a file validates each move and rebuilds the position. The file contains completed turns. Use the [completed Hinge study](examples/hinge-finish.json) or [seeded duel](examples/sounding-23.json) as a starting point.

## Implementation and checks

The game uses native JavaScript modules, CSS, Canvas 2D and local storage. There are no runtime services or third-party assets. The plate is drawn from a signed distance field around the current play area. Two painted beacon silhouettes and separate round/cross destination marks convey the active phase.

- `node tests/engine.test.js` exercises queen rays, source seals, actual loss, replay, seeded connectivity and the endgame navigator.
- `python -B tests/browser.py` checks Chromium with Python Playwright installed and captures the desktop, touch and endgame states.
- `python tools/offline.py` rebuilds the offline page from source using the Python standard library.
- [Design comparisons and source study](DESIGN.md) cover rules, adversarial search and board input.

The navigator searches the complete continuation at eight or fewer open cells. Larger positions use a two-ply search with ranked opening candidates. Original assets and source were created for this project.
