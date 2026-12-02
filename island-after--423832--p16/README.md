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

## Solve and revisit

At eight open cells or fewer, **Explore endgame** evaluates every legal combination of slide and seal. Pick a candidate to see which beacon can force the win. The miniature chart plays its continuation one full turn at a time, with the current two coordinates and the flooded square. Closing the table returns to your original game.

After the last move, **Game debrief** links to the first seal that separated the two beacons, when a separation occurred. It also finds the first move in the solved endgame that surrendered a forced win, or links to the start of exact analysis. Open the [22-turn Narrows replay](examples/narrows-crossing.json) to inspect its turn-15 separation and the winning alternative before turn 21. [Game debrief](evidence/crossing.png) · [Alternative line](evidence/variation.png)

## 中文速玩

双击 `offline.html`，或运行上文的本地服务器命令。用珊瑚色灯塔走到圆点，再从新位置选一个叉号把该格永久淹没。两次选择都沿横、竖或斜线，不能穿过海水或对手。谁先无路可走，谁就输。**New game** 可选双人同屏、随机种子岛和三个残局。把示例牌谱导入 **Record file → Open JSON** 即可复盘。

[规则与分析测试结果](evidence/v3-rules.txt) · [对局抽测](evidence/navigator.txt) · [盲审问题与实测修正](evidence/v2-review.md) · [封锁阶段](evidence/seal.png)
