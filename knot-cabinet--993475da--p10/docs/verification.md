# Evidence ledger

| Stage | Question | Actual result |
|---|---|---|
| V0 | Can a projected, closed polyline identify the right crossing and cut the right strand? | Four fixtures passed. The 240- and 960-sample axial views produced 3, 4, 5 and 8 intersections. A bow-tie fixture produced a depth difference of 4. Mirrors reversed every sign, z inversion swapped every upper/lower branch, cyclic gaps merged, and coplanar/collinear fixtures were detected. [TAP output](../evidence/v0-geometry.tap) |
| V1 | Can a person make and keep a proof? | Chromium 156 ran six workflow groups, including mouse and keyboard rotation, recovery from a degenerate projection, a real SVG download with independent XML parsing and browser reopening, repeated matching download bytes, and a mobile touchscreen drag. [Runtime log](../evidence/browser.json) |
| V1 visual self-check | Does the plate and every control fit on desktop and mobile? | Opened the actual desktop and full mobile screenshots. The large default proof shows three interrupted lower strands and unbroken upper ones. On the narrow layout the controls follow the proof in a single column. Mobile viewport was 412 CSS px wide, with no document overflow. [Desktop image](../evidence/desktop.png) · [Mobile image](../evidence/mobile.png) |

The editable curve, the frozen proof and download share the same pure rendering function. The sample [trefoil engraving](../evidence/trefoil.svg) is generated from the default state. The browser test additionally selected an oblique, mirrored, open-field oxblood proof with a 12-unit gap. Both independent downloads from that proof had the same SHA-256 recorded in the runtime log.

## V2 · Preserve over-strands in the engraving

Revision 23b4073 is the reviewed V1. Its original screenshots and `browser.json` remain at the paths above. The [blind visual review](../reviews/visual.md) and [independent functional review](../reviews/acceptance.md) identified upper-strand loss in oblique/low proofs, a long mobile return path, and an unclear export action. Owner /root/p10 reproduced the old Low trefoil with an 81.54-unit worst missed upper-branch probe. An unconstrained underpass interval had swallowed an upper visit elsewhere on the same closed curve.

The cut planner now reserves arc-length on both visits, including across the sample seam. It scales the cable and the gap together to keep all visits separate. The former Low trefoil at 64°/68° still preserves its upper centerlines in preview, but its available space falls below the edition's 0.9 mm cable threshold. Studio export identifies this before freezing. The Low preset now keeps the 68° tilt with a 92° azimuth that prints for every specimen and supported setting. All 144 specimen/preset/layout/reflection/gap-extreme-and-default combinations passed checks on the actual serialized centerline. The regression checks both sides of each upper visit and requires every lower tangent to be interrupted. [Executed vector regression](../evidence/engraving-final.tap)

## V3 · Inspect and pull the proof

The gap control now reports physical dimensions. When clearance forces a smaller print setting it shows the fitted gap and line width. **Inspect crossings** steps through marked intersections and reports their acute angle. The overlay stays in the studio while the print uses only the engraving. **Back to proof** gives phone users a direct path from the controls to the updated plate. **Freeze & export** names the output step.

Chromium downloaded and parsed all 12 specimen/preset combinations. Across these files the maximum distance between a projected crossing and an inked centerline was 0.00460 SVG units (SVG paths are rounded to hundredths). The original standalone, keyboard, touch and deterministic-repeat checks also passed. The owner opened the new desktop, mobile and frozen-proof screenshots; the latter shows the eleven-crossing figure eight and its download control. No physical press test was performed. Independent retest is recorded separately by the review team.

[Actual browser report](../evidence/browser-final.json) · [Desktop](../evidence/desktop-final.png) · [Mobile](../evidence/mobile-final.png) · [Frozen plate](../evidence/frozen-final.png) · [Downloaded figure-eight plate](../evidence/figure-eight-low.svg)
