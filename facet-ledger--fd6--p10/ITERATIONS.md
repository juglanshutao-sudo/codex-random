# Iteration record

## V0 · 2026-12-02 · analytic feasibility probe

Before building the tier parser or drawings, clip a unit cube with x+y+z ≤ 2.4 (translated into a centered frame). The rejected simplex has side intercepts 0.6. Its volume is 0.6³/6 and triangular cap area is √3·0.6²/2. Require absolute error below 10⁻¹² for both, paired boundaries and Euler characteristic 2.

Ran `PYTHONPATH=. python tests/probe.py`. The cap has area 0.311769145362398, retained volume 0.9640000000000001, 10 vertices, 15 edges and 7 faces. Maximum half-space violation was zero. [Raw V0 result](evidence/v0-oracle.json)

## V1 · 2026-12-02 · end-to-end proof

Replayed both original example designs and reopened the saved high-table proof. High and low cuts first differ at step 25, leaving an additional 29.837014 mm³ in the high design. Low-table erasures F017–F024 identify all eight prior crown cuts. Extended the simplex oracle to four intercepts, exercised both index signs, scaled the design across six orders of magnitude, checked a seeded 45-plane replay, and deliberately corrupted the CSV to test reopening. [Command transcript](evidence/verification.txt)

**Visual choices.** Compared four structures using the native [Codex Designer method](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native), consulted 2026-12-02.

| Direction | Arrangement and tradeoff |
|---|---|
| Workshop engraving | One large oblique object with direct leaders. It gives a quick sense of shape, but obscures the pavilion. |
| Step contact sheet | A strip of silhouettes exposes successive cuts. A 25-step example makes each diagram small on paper. |
| Polar index dial | A radial gear scale explains rotation, but consumes room needed for facet widths and profile. |
| Survey plate, selected | Crown and mirrored pavilion share the upper row. Profile and cut key sit beneath. A serif title, dark outlines and flat tier colors keep the paper legible in grayscale. |

Rendered the emitted SVG in Inkscape, inspected the 1120 px and 680 px rasters, exported a one-page 841.89 × 595.276 pt PDF, and reopened the PDF through Poppler at 900 px. Checked sides, visible label 25 in the crown, face 13 at the bottom of the pavilion, the narrow girdle's visible front numbers, and the printed legend. The local Chromium headless process stopped at its crashpad socket in the sandbox. Browser-specific HTML pagination awaits independent inspection. The actual sheet PNG and printable PDF are included.

**Comparative gaps.** USFG's worked instructions include physical recovery, Gem Cut Studio offers interactive meetpoint locking, and GemCad handles refractive optics. The CLI currently exposes the exact numerical consequence of a specified offset. Resolving a desired meet back to a required offset would close a useful part of the second gap. Designer reference methods supplied the output review procedure. All geometry, examples and diagrams are original.
