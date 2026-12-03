# Independent final operating and print review

I retested revision 1540a242d251c3620c745e04e29a10801fca8607 against the first visual review. The checkout's product files matched that revision. A fresh Chromium profile exercised the live editor. The print measurements below came from its actual SVG downloads, printed through the browser's PDF pipeline and inspected as vector paths.

## The four first-round findings

| Finding | Retest result |
| --- | --- |
| Ray meaning and tiny labels | Resolved. Separate solid and dashed legend rows show the direction from drawing to mirror to eye. Both indexed readouts are 13 CSS px even on a 320 px viewport. Arrowheads and a visible double-slash mark explain the default overlapping rays and shortened eye distance. The small 3R label measures 8.4 px at 320 but the adjacent 12 px text supplies the distance independently. |
| Orientation of the illustrated band | Resolved. In calibration mode both the screen gallery and downloaded artwork visibly contain left-pointing arrows and reversed image numbers. The stage shows the right-pointing arrow and upright digits, with a note explaining the comparison. |
| Standalone instructions and line types | Resolved. The downloaded strip describes the outer cut, flexible outer band, fold lines on the central polygon and the precise destination of each glue tab in Chinese. The jig identifies the observer orientation and the radial center pairing. Thin dotted cell lines, dashed core folds and solid cut outlines are visually distinct on the proof. |
| Accessible scene description | Resolved. Switching to plain paper and a calibration target updates the canvas name to the correct background, right-facing arrow and current cell. The diagram reports both selected indices. |

## Flow and registration

- Starting and pausing projection worked. Setting 15 rpm in reverse moved the drum backward. Responsive views at 320, 360, 390, 610, 611, 768, 800, 801 and 1280 CSS px remained within their viewport, with the two optical legend rows at 13 px throughout.
- I tested three facet counts, five strip offsets (−0.75, −0.49, 0, +0.49 and +0.75 cell) and three observer positions (center, −45° and +45°). At centered incidence, mirror 01 hit the last cell at −0.75 and cell 02 at +0.75. Its own cell stayed visible at offsets of ±0.49. With either tilted observer, selecting the last cell and stepping forward and back wrapped correctly at all offsets and counts.
- At 12 facets, 120 mm and +0.75 cell, the calibration arrow was visibly displaced, the eye saw cell 02 from mirror 01 and the correction was 22.50° or 23.56 mm clockwise. The independently calculated angular and arc distances agreed for the full sweep. Reset restored cell 01 and a pixel-identical centered stage. No uncaught runtime errors occurred.
- Both 8 × 160 mm and 16 × 100 mm strip/jig pairs downloaded with the appropriate file names. Both strip proofs had three continuous outer-cut paths and N−1 internal fold rules. On the outward facing core the numbering was 1, N, N−1, …, 2, matching the reversed winding relative to the inward-facing band. Both jigs had the requested diameter and N radial guides with the expected length of diameter/4.

## Remaining print finding

A4 landscape, scale 100% and **zero browser margins** produced a single page and a 50.021 mm gauge for all four downloads. Changing only the browser margins to 10 mm produced **two pages and a 46.789 mm gauge** for every file. The stated 100% print setting alone therefore permits a 6.4% error. The physical drum or jig would be undersized if a maker continued without remeasuring it.

I served an in-memory control and a copy of the default SVG containing an embedded page rule. With the same explicit 10 mm print margins, the control again produced two pages and 46.789 mm. Adding the declaration below produced one page and 50.021 mm. This trial made no change to the project files.

```css
@page { size: A4 landscape; margin: 0; }
```

The correction should be applied to both downloads and checked at common browser margins. The digital proofs establish the output scale; this review did not build or measure a physical drum.

[Independent browser and print probe](visual-final-probe.py) · [Phone orientation comparison](visual-final-phone.png) · [Displaced calibration target](visual-final-offset.png) · [Actual strip print proof](visual-final-printed-download.png) · [Actual jig print proof](visual-final-printed-jig.png)
