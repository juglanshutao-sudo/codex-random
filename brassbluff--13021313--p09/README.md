# Brassbluff · 黄铜信使

Open **[index.html](index.html)** in a modern browser. A guild courier claims there are at least two fives among eight private dice. Your pouch contains four. Vouch for a true claim, challenge a false one, or raise the count and make the courier decide. Spend one of your two inspection seals when another die could change the call. The first courier to lose three standing loses the match.

A new match starts automatically. **Rulebook** covers all moves. **New match** sets an explicit seed or opponent. **Match ledger** lists bids, reveals and settlements, exports a JSON record, and replays the decisions without overwriting the current position. Browser storage remembers the current match on the same origin. For a consistent local origin, run `python -m http.server 3339 --bind 127.0.0.1` here and open http://127.0.0.1:3339.

`engine.js` implements seeded separate streams for dice and policy, public inspection and deterministic replays. The bot receives a redacted decision view and reproducible policy randomness. The app stores the seed openly for reproducibility. It is a local single-player game, so a person with developer tools could reconstruct hidden hands.

Run `node tests/v0.cjs` for the evidence probe and `node tests/engine.cjs` for independent odds enumeration, bid boundaries, privacy invariance, budgets and 400 terminal matches with exact replay. The desktop and mobile browser flows use Python Playwright and the system Chromium binary. Original art can be rebuilt with `python art/engrave.py` (Pillow).

[Design choices](design.md) · [Reference comparisons](references.md) · [Stage evidence](stages.md)

The current edition mixes credible claims with deliberate bluffs. Guildmaster uses public verdicts from earlier dispatches. Both sides see each inspection. Historical records replay with their original policy. After a round, open **What could I know?** for the odds supported by your own pouch and any dice you inspected.

Run `node tests/balance.cjs` to reproduce [the five-strategy comparison](strategy.md) and `python tests/browser.py` to repeat the complete Chromium flows. [Phone at the opening](evidence/v3/mobile.png) · [Phone after inspection](evidence/v3/mobile-inspected.png) · [Desktop dispatch](evidence/v3/desktop.png) · [Playthrough record](evidence/v3/sample-match.json) · [Independent V1 player review](reviews/ordinary.md)
