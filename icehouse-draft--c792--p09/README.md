# Icehouse Draft

A short solo drafting game on a disappearing ice market. Choose two neighboring blocks, collect their face values and ship matching cargo. Skipper Vale chooses from the same chart and has a different standing order.

![The opening chart, scoreboard, and standing order](evidence/desktop-v3.png)

## Play

From this directory run the following command with Python 3, then open the localhost address it prints. No package installation, account or network service is required by the game. A recent browser with JavaScript modules, Canvas and native dialogs is required.

```sh
python3 serve.py --port 8099
```

Click a block, then an edge-sharing neighbor. Outlined mates help with the second pick. The two-block preview shows points, warming and melt. **Draft pair** commits. You can choose another block before committing. Keyboard users can Tab to a tile, use arrow keys to move and Enter or Space to select. On a phone, tap the tiles and the draft button.

### Winning a match

Each drafted block scores its printed points. Remaining orthogonal neighbors of the cut each lose one point. A block reaching zero vanishes, and newly melted blocks do not cause further melting. The standing order shows the collected and required quantity of two cargo types. A shipment consumes two blocks of its first type and one of its second type, then adds six points. Unit counts survive between cuts and surplus stays in the hold. **View rival** reveals Vale’s order.

The two captains alternate. Vale weighs points, cargo towards its order and the strength of the best immediate reply. When the chart has no adjacent pair, the higher score wins. Equal totals share the win. The captain taking the last pair can leave the other without a final cut.

### Save, recover and replay

Committed turns save to local browser storage under the current origin. **Match desk** starts a seeded deal and imports or exports JSON match files. The format saves only the seed and the human’s committed positions, in zero-based row-major order. Loading reconstructs every change and opponent response. Invalid files leave the current match in place. Match files use a versioned rules identifier. The same seed and picks reproduce the same game with this version. An exported file can move between browsers or ports.

The **Replay** control in the ship’s log lets you jump to the opening or any cut, advance one move at a time, and return to the live save. Import [the sample match](evidence/sample-match.json) for a completed example. On NORTH-17, cuts E4+E5, A1+A2, A5+B5 and D3+E3 gave the human 24 face points and two shipments. Vale finished with 18 face points and two shipments, for a final score of 36–30. [Browser run](evidence/browser-v3.json)

### Study the endgame

With at most 12 blocks left and a legal pair available, **Analyze endgame** computes the final margin for every possible cut if both captains play optimally. Select a pair to inspect a full continuation. In a live game, **Mark this pair** returns to the board for a forecast. In a replay the table also handles positions where Vale acts next. Vale’s usual one-reply strategy still controls live matches.

In the sample match, replay cut 6 to see a nine-block position tied at 27. E2+E3 can secure a six-point win. D2+E2 lets a perfect rival force a tie. The six choices cover 21 distinct search positions. [Endgame table](evidence/endgame-v3.png) · [Machine-readable continuations](evidence/endgame-example.json)

## Checks and provenance

- Run `node tests/engine.test.mjs` with Node 20+ for geometric and stock-conservation checks, deterministic regeneration and invalid imports across 32 seeds. [Validation transcript](evidence/engine-v1.txt)
- Run `python3 evidence/v0.py` to reproduce the initial spatial-risk experiment. [Probe and stage record](evidence/stages.md)
- Run `node tests/endgame.test.mjs` for an independent exhaustive rules implementation, covering every legal opener and reported margin on 31 small charts. [Solver transcript](evidence/endgame-v3.txt)
- Optional browser verification uses Python Playwright and a system Chromium. Install Playwright with `python3 -m pip install playwright`; install Chromium from your operating system's package manager or run `python3 -m playwright install chromium`. Run `python3 tests/browser.py` from this directory. It uses an ephemeral loopback port and regenerates the PNGs and sample file.
- All drawing code is original. The mountain panorama, sea contours and faceted blocks are drawn locally with Canvas. Typography uses installed fonts. [Four design directions](evidence/design.md) · [Rules research](evidence/references.md) · [Component hashes](evidence/v3.sha256)
- MIT license. The sample and screenshots are included under the same license.
