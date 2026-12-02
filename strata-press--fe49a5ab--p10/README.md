# Strata Press

Build a geological print by depositing rock, cutting a channel and displacing a fault. Change the age of a fault and compare the way younger beds drape over it. Everything runs locally in the browser.

![Strata Press in Chromium](evidence/desktop.png)

## Open the studio

From this directory run the following command, then open http://localhost:8000 in a modern browser.

```sh
python -m http.server 8000
```

Select a row in **Event history** to change its material, position or intensity, move it earlier or later, or remove it. Select **Deposit**, **Erode** or **Fault** to append a new event. The history reads from oldest to youngest. The starting plate contains seven events. **Reroll seed** keeps the event list. The landscape seed controls the basement shape, textures and the individual deposition and erosion profiles.

**Replay** advances through one event at a time. Drag **Geological time** to inspect a stage. **Inspect** opens the current plate at native size. Choose 200% and pan to read small print details, or **Fit plate** to see the composition. **Export SVG** downloads that exact stage. **Save recipe** always downloads the entire history. **Open recipe** restores a JSON file; malformed files leave the current work intact. The browser also retains your last recipe and replay position when local storage is available. A recipe holds up to 24 events and a seed from 0 to 999999. First-edition files retain their original drape geometry when loaded. New compositions use a smoother 25-column depositional kernel.

## Inside the print

181 columns store basement and depositional contacts in section-space units. Deposition builds a variable-thickness bed with local draping. Faults translate existing contacts on the right side. Erosion cuts a localized channel through the exposed layers. Grain, laminae and contours are clipped to surviving rock. Plate framing adapts vertically to the exposed range. This is a stylized 2-D composition process. There are no field measurements, physical depth units, sediment transport rates or ages.

## Verify

Node runs the standalone model tests. Browser verification uses Python, Playwright, Pillow and a Chromium executable on PATH; set CHROMIUM for another executable.

```sh
node --test --test-isolation=none tests/model.cjs
python tests/browser.py
```

The browser test performs desktop and touch operations, reloads saved work, reopens downloaded recipes, inspects at 200% and raster-compares the exported SVG with the live preview at two display sizes. The model tests also check archival reconstruction and the fault drape. The screenshots and run records are in [evidence](evidence/). [Design and studied sources](docs/design.md) · [Iteration record](docs/iterations.md) · [Mobile screenshot](evidence/mobile.png)
