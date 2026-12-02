# Independent acceptance — Knot Cabinet

Reviewer /root/visual_review tested 23b4073. **Repair required for crossing fidelity on selectable presets.** The studio and vector download work; the accuracy of the drawing breaks on some offered views.

## High — False six-crossing portrait can be frozen

1. Open the page, leave Trefoil, Catalog plate and the default gap of 5 selected, and press **Low**.
2. Press **Freeze plate**, then **Download SVG**. I performed these actions in a fresh 360 × 720 Chromium session. The file is a self-contained 240 × 180 mm SVG with six advertised crossings, azimuth 64°, tilt 68°, and an empty issues array.
3. I parsed its exported cable centerline and measured the distance between each projected intersection and the nearest inked centerline segment. Distances in viewBox units were 12.28, 52.78, 81.07, 70.17, 8.51 and 0.00. The full cable width is 27. At least three of the advertised crossing positions therefore have no cable at all. Only one of six retains its expected over-strand center point.

The renderer computes each local notch without ensuring it preserves the over-strand at a nearby crossing. Inspection of the supplied diagram geometry also found lost over-strand centers on the default-gap Figure eight / Oblique (1 of 4), Cinquefoil / Low (4 of 10) and Eight-nineteen / Low (2 of 11). The README mentions merged cuts, but this output removes a crossing it still prints in its count. Preserve the upper arc at every published crossing, or flag an unrenderable view before export. Cover the selectable presets with a drawn-crossing regression check.

## Passed and boundaries

The four shipped geometry tests passed independently. Chromium 156 also passed the supplied browser suite on desktop and a 412 CSS-pixel phone emulation: four specimens and axial crossing counts, rotation by pointer, keyboard and touch, invalid-angle recovery, changing palette/gap/layout, freeze, repeatable standalone download and editing after freeze. My separate Low-preset download reopened and exposed the stated metadata without script errors. README instructions are reproducible for the basic print workflow. No physical printer or external vector editor was used.

## Independent closure at b943957 — accepted

I returned the trefoil to the original failing azimuth 64°/tilt 68° by dragging the public preview in Chromium. The studio displayed “insufficient print clearance” and disabled freeze. Selecting the revised Low preset (92°/68°) recovered immediately. On a 360px touch viewport I froze and downloaded the revised Low trefoil, reopened its bytes as SVG, parsed the actual engraving path, and measured the distance from each of the four advertised crossings to that path. Each distance rounded to 0.00 viewBox units. The print was 240 × 180 mm with a fitted 0.954 mm gap and 5.154 mm line.

A separate geometry sweep parsed the rendered SVG path for every combination of four specimens, three named views, twelve gap values, two mirror states, and two layouts. All 576 rendered. Across 3,696 crossing centers the greatest distance to the engraved centerline was 0.00519 viewBox units (coordinates round to two decimals in the SVG). The shipped Chromium suite also completed actual downloads for all 12 specimen/preset pairs, inspected the crossing-view overlay and tested keyboard and touch interaction; zero browser errors. The original high-priority export defect is closed.
