# Visual review, first pass

## First impressions from the supplied renders

I opened desktop.png, mobile.png and print-preview.png before reading the implementation or design documents. The moving-fox picture is clearly the focus. Play, stepping and the orange selected drawing are easy to locate. The diagram appears to show the physical picture ring and a central mirror polygon. Its facet numbers and observer caption are already difficult to read on desktop and too small on the phone. The straight red ray at the default position looks like one line. I cannot infer which part represents light arriving from a drawing and which part goes back to the eye. The two counters help me find the current drawing.

The phone stacks the viewer, its controls and the optics panel in reading order. The English title fits on this phone. The fox faces right in the film and thumbnail strip and left on the printable plate. That may be intentional for a mirror device, but the screen does not explain which drawing I am looking at. The printable plate is clean, with numbered frames, right-hand joining tabs, a faceted core and a 50 mm calibration line. The plate switches to English for instructions despite a predominantly Chinese interface. The band, mirror-core caption and scale are visibly separate. The viewer cannot infer where to cut and where to fold purely from the band and core line styles. The page supplies a useful short assembly sequence; its current screen wording describes two strips.

## Findings for revision

| Priority | Finding | What would resolve it |
| --- | --- | --- |
| High | The on-page diagram does not explain a ray's path. At 0° the dashed and solid segments overlap. At 10° they visibly separate, but the viewer still has to infer their purpose. The 3R observer is drawn at 1.43R without a visible distance break. The facet numbers measure 3.4 CSS px at 320 px viewport width, 4.3 px at 390 and 6.8 px at 1280. | Provide readable on-page labels or a key for the picture strip, mirror and observer. Show the tracing direction and mark the distance break or use to-scale geometry. Make the selected position intelligible at phone width even when the two rays coincide. |
| Medium | The intro promises to show reversed artwork becoming a normal image. On both screen sizes the gallery labelled 逐格画带 and the stage both show a right-facing fox. The downloadable band shows a left-facing fox. The calibration plate confirms that its numerals reverse as well. | Explicitly distinguish original art from the physical band, or show the actual print orientation in the gallery. Make the comparison visible without downloading. |
| Medium | The detached SVG uses English instructions throughout. Solid vertical rules divide both the rounded picture strip and the folded core. The dashed tab outline is a cut edge. The plate omits a fold/retain/cut distinction and the join order for tabs when closing the loop. | Use the interface language for standalone assembly steps. Specify the outer cuts, continuous band, core folds, join order, glue placement, reflective side and 100% calibration. |
| Low | In calibration and plain-paper mode the canvas accessible name still describes a fox in a nighttime forest. | Change the image description when subject or scenery changes. |

## Independent checks

Reviewed implementation revision 10687739312f9a3b2aec5ac850244f8c6e28cfc8. The later checkout present while running the probe had identical index.html, style.css, studio.js, optics.js and drawing.js. The tests used a fresh Chromium instance, ordinary UI controls, an HTTP loopback server and the actual browser downloads.

- Default 12-facet previous and next wrapped 01 → 12 → 01. For 8, 12 and 16 facets, choosing the last frame with observer +45° selected the expected mirror and drawing, then advanced to 01. Selecting 01 with observer −45° centered the drum at 315° in each case.
- At 12 facets and observer 0°, the center readouts were 01/01 at 14.9° and 15.0°, 02/02 at 15.1° and 01/01 at 359.9°. Reverse playback at 50 rpm moved back from 359.9°; the readouts held after pause. A right-facing calibration arrow and upright number 01 appeared in the reflected view at 10°.
- The horizontal page width matched the viewport at 320, 360, 390, 610, 611, 630, 768, 801, 1024 and 1280 CSS px. Angle slider and numerical readout did not overlap. The angle slider was 36 px wide at 320 px. No uncaught page errors occurred.
- The downloaded 8 × 160 mm and 16 × 100 mm calibration sheets both declared 297 × 210 mm and produced one A4 landscape PDF page at 100% with zero margins. The 8 × 160 mm PDF's vector calibration line measured 50.021 mm. Its screenshot shows the left-pointing arrows, reversed image numbers, correctly ordered independent cell indices, joins and all eight mirror panels within the sheet. Physical printing, assembly and viewing on a real drum were outside this digital review.

[Operating probe](visual-probe.py) · [Shifted optical view](visual-bench.png) · [Largest octagonal print layout](visual-plate-8x160.png)
