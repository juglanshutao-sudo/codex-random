# The Salt Council · 盐井议约

A small, complete browser strategy game for one player. In the fictional Bracken Estuary, issue one public-work order in each of six weeks. Salt extraction funds the treasury while raising next week's soil salt. Irrigation can restore a harvest. A strong levee protects the stores during spring tides. Visible faction thresholds and fortnightly ballots determine who stands behind the charter.

## Play

Open `index.html` in a modern browser, or run this command inside the project and open the displayed local address.

```sh
python -m http.server 8000 --bind 127.0.0.1
```

Choose a work on the map or order sheet. **Preview this order** shows its full weekly settlement. **Issue order** commits it. Win with grain remaining, at least two seals, and a majority in week six. The Field guide explains every threshold and settlement rule. The interface is in English.

**Seed KESTREL** opens by default. From **New season**, choose a repeatable seed. The browser saves issued orders to local storage. The Season ledger can export JSON, restore a file, and step through past orders. A new or restored season replaces the active season. Export first to keep multiple games. Storage for a local file can vary by browser; use the loopback server for a stable origin.

## Reproduce

The game runs with no build, network requests beyond local assets, runtime dependencies, or install. Node is used for independent math checks and strategy enumeration. Optional UI tests require Python, Playwright and Chromium.

```sh
node tests/engine.test.js
node tests/balance.js
node demo/show.js demo/green-inheritance.json
python tests/browser.py
```

The browser test hosts the game on a temporary localhost port and exercises desktop, touch, reload, exported JSON restoration, order replay and both outcomes. It captures screenshots under `evidence/`. If Chromium is outside PATH, supply `CHROMIUM_PATH`. To regenerate the original illustration, install Pillow and run `python art/illustrate.py`.

## Sample and evidence

- [Exported winning season](demo/green-inheritance.json) and [resolved report](demo/season-report.txt). Use the import control to replay this seed and sequence.
- [Desktop](evidence/desktop.png), [mobile](evidence/mobile.png) and [ending](evidence/ending.png).
- [Balance enumeration](evidence/v0-balance.jsonl), [rules tests](evidence/v1-tests.txt), [browser observations](evidence/v1-browser.json).
- [Design alternatives](docs/design.md), [source and rights notes](docs/references.md), [iteration record](docs/iterations.md).

All resource values are fictional game units and outcomes describe the model. Balance enumeration covers six named seeds, and browser verification covers Chromium. No multi-player, server account or real agricultural data is involved.
