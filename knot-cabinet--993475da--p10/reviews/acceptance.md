# Independent acceptance — Knot Cabinet

Reviewer /root/visual_review tested 23b4073. **Repair required for crossing fidelity on selectable presets.** The studio and vector download work; the accuracy of the drawing breaks on some offered views.

## High — False six-crossing portrait can be frozen

1. Open the page, leave Trefoil, Catalog plate and the default gap of 5 selected, and press **Low**.
2. Press **Freeze plate**, then **Download SVG**. I performed these actions in a fresh 360 × 720 Chromium session. The file is a self-contained 240 × 180 mm SVG with six advertised crossings, azimuth 64°, tilt 68°, and an empty issues array.
3. I parsed its exported cable centerline and measured the distance between each projected intersection and the nearest inked centerline segment. Distances in viewBox units were 12.28, 52.78, 81.07, 70.17, 8.51 and 0.00. The full cable width is 27. At least three of the advertised crossing positions therefore have no cable at all. Only one of six retains its expected over-strand center point.

The renderer computes each local notch without ensuring it preserves the over-strand at a nearby crossing. Inspection of the supplied diagram geometry also found lost over-strand centers on the default-gap Figure eight / Oblique (1 of 4), Cinquefoil / Low (4 of 10) and Eight-nineteen / Low (2 of 11). The README mentions merged cuts, but this output removes a crossing it still prints in its count. Preserve the upper arc at every published crossing, or flag an unrenderable view before export. Cover the selectable presets with a drawn-crossing regression check.

## Passed and boundaries

The four shipped geometry tests passed independently. Chromium 156 also passed the supplied browser suite on desktop and a 412 CSS-pixel phone emulation: four specimens and axial crossing counts, rotation by pointer, keyboard and touch, invalid-angle recovery, changing palette/gap/layout, freeze, repeatable standalone download and editing after freeze. My separate Low-preset download reopened and exposed the stated metadata without script errors. README instructions are reproducible for the basic print workflow. No physical printer or external vector editor was used.
