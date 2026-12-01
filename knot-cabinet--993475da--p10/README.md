# Knot Cabinet

Rotate a spatial knot, look for a satisfying arrangement of crossings, and freeze a 240 × 180 mm vector print. Each engraved strand passes through the actual depth-ordered crossings of a single closed curve. A new viewing angle can reveal more crossings of the same knot.

[Open the studio](index.html) · [Open the example SVG](evidence/trefoil.svg) · [Desktop](evidence/desktop.png) · [Mobile](evidence/mobile.png)

## Make a print

1. Open `index.html` in a browser, or run `python -m http.server 8000` in this directory and visit `http://localhost:8000/`.
2. Choose the trefoil, figure eight, cinquefoil or eight-nineteen. Drag the plate to rotate, use the three fixed camera presets, or focus the image and press the arrow keys. Shift increases the rotation step from 3° to 15°.
3. Mirror the projection, adjust the crossing gap, choose a palette and select a catalog or open-field layout. If strands graze or overlap, change the angle before freezing the proof.
4. Choose **Freeze plate**, then **Download SVG**. Open the downloaded file in a browser or vector editor. **Return to studio** keeps the editable settings.

The interface uses system fonts and works offline after the files are available. JavaScript runs locally. The exported SVG contains its own colors, engraving paths, dimensions and a JSON settings record in its metadata.

## Mechanism and evidence

Every selection supplies a 3D embedding with 480 cyclic samples. The camera projects the points onto a plane. The solver locates intersections, interpolates camera-space depths, and removes an arc-length interval only from the lower strand of each individual crossing. Angled cuts account for the cable width and chosen gap. The renderer engraves remaining runs with ten narrow parallel strokes. Complete overlapping cuts can merge on complex projections. 

* [Design decisions, data sources, four directions and three references](docs/design.md)
* [Stage record and verification details](docs/verification.md)
* [Hand-computed and analytic geometry tests](tests/geometry.test.cjs) · [Executed V0 results](evidence/v0-geometry.tap)
* [Browser workflow](tests/browser.py) · [Executed browser results](evidence/browser.json)

Run `node tests/geometry.test.cjs` for the numerical suite. For UI verification install the Python `playwright` package with a Chromium installation, then run `python tests/browser.py`. The test serves the project and downloaded file on loopback. Set `CHROMIUM` to a browser executable if necessary. Add `--capture` to regenerate both screenshots and the browser report.

Batch 20261201-993475da, project P10. Owner /root/p10. Category A, interactive art. Implementation, evidence and generation code are contained in this directory.
