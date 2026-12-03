# Final visual, print and section review

I served the application files from frozen revision 7e56f4c70a5267043093b4889d71b612b90ee5ab and operated a fresh touch-enabled mobile Chromium session. The checks used the page controls, actual browser downloads, PDF paths and rendered SVG marker positions.

## First-round issues

| Concern | Independent retest |
| --- | --- |
| Detached print guide and identity | The actual exported grayscale PDF shows the bilingual project name 南岸纸街 · Lantern Lane, four stroke samples, printed-face orientation, cut/score instructions and the reverse-fold sequence. The dash and dash-dot samples remain distinguishable without color. The single native PDF page measures 297.000 × 210.000 mm; its vector gauge measures 50.000 mm. The matching SVG contains the project name and all four style samples. |
| Phone selection dimensions | A 13 px line directly below the model names the selected building and gives H and D. The 320 px example reads “Clockmaker’s atelier · H 68 mm · D 19 mm.” |
| Long-title layout and horizontal overflow | The same legal 64-W title used in V1 occupies one 36.7 px row at 320 px. Its final characters are elided and the rename control retains the full name. The workbench begins at y = 148 px. The document remained within the viewport at eight widths from 320 to 1280 px. |

## Selected-building side section

I selected the atelier and winter garden through the lineup, adjusted the opening angle and tapped both section export buttons. The on-screen labels and file contents followed the selected building. The SVG's 256 × 190 mm physical size matches its 256 × 190 coordinate system.

For an independent reference, let H be the façade length, D the top depth and θ the opening angle. The ridge traverses a circle of radius H centered over the fixed foot at (D, 0). The law of cosines gives squared distance from the spine to the ridge as D² + H² + 2DH cos θ. Intersecting that circle with the spine-distance circle yields the signed horizontal position and the nonnegative rise. I checked all 181 integer angles in each exported CSV, including both flat endpoints, and independently measured visible marker coordinates and rigid segment lengths in the SVG files.

| Selected building | H × D | Opening | SVG ridge position / rise | SVG top / façade | Maximum CSV coordinate error |
| --- | --- | --- | --- | --- | --- |
| Clockmaker’s atelier | 68 × 19 mm | 61° | 51.9671 / 59.4741 mm | 19.0000 / 68.0000 mm | 0.00004854 mm |
| Winter garden | 47 × 33 mm | 118° | 10.9348 / 41.4985 mm | 33.0000 / 47.0000 mm | 0.00004973 mm |

The mobile winter-garden panel displayed the rounded rise, position, extents, rigid lengths and signed fold angles. A pending 90 × 33 mm edit exceeded the 97 mm closed limit and blocked section export. Changing its height to 44 mm produced a new sweep matching the same independent formula at all 181 angles. No JavaScript errors occurred.

The reported first-round issues are resolved in this browser. Geometry and output scale were checked digitally. Actual paper cutting, scoring, material thickness and physical folding remain unverified.

[Raw measurements](visual-final-raw.txt) · [Rerunnable browser and geometry probe](visual-final-probe.py) · [320 px title and dimensions](visual-final-title.png) · [390 px live section](visual-final-section.png) · [Grayscale raster of downloaded PDF](visual-final-print-gray.png)
