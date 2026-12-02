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

## V2 · 2026-12-02 · independent review corrections

The independent reader of V1 identified the gear and facet families but could not recover each tooth and offset from the diagram. The technical reviewer confirmed Chromium printing and replicated two valid-input failures on frozen commit `ddd2529743122fb72df07341e69d1fe2b4de6b77`. An intact 0.001 mm cube printed zero dimensions and zero volume, and the permitted 56-character all-W title lost eight characters in the printed sheet. Their independent plane-triple intersection and SciPy hull oracle also matched the 50 Meridian high/low boundaries to within 2.45×10⁻¹⁰ mm³.

Added scale-aware numeric formatting to CLI, sheet and HTML, conservative SVG title sizing and wrapping for the HTML heading. The first page now includes ordered gear indices and resolved offsets for compact tiers. For long or mixed-offset tiers, it directs readers to the full sequence. Replaced the sample diagram-only PDF with a complete printable packet. Each prior V1 proof still verifies using its archived layout. A compatibility test pins the original diagram digest.

Replayed the tiny all-W reproducer. The CLI and page now show 1e-09 mm³ and all three dimensions read 0.001 mm. PyMuPDF recovered all 56 W characters from the Inkscape PDF, with bounding box X = 30.11–702.32 pt inside the 841.89 pt sheet. [Boundary rendering](evidence/boundary-preview.png)

Printed the new HTML in Chromium single-process mode with all page traffic blocked and reopened every sheet as a Poppler raster. Page 1 contains the diagram and tier settings, page 2 contains F001–F011, and page 3 contains F012–F025 with repeated headings. The PDF has three landscape A4 pages. [Complete packet](evidence/meridian-sheet.pdf) · [Last schedule page](evidence/schedule-preview.png)

## V3 · 2026-12-02 · meetpoint-constrained placement

Added a third input mode that solves the plane offset from an existing vertex, closing part of the Gem Cut Studio meetpoint-setting gap identified at V1. Select three live faces and the normal's index/angle. The solver intersects the faces' boundary vertex sets, rejects missing or ambiguous targets and records the resolved coordinate before material removal. Re-evaluation occurs before every cut, so stale references cannot silently move a plane.

An independent cross-section formula tests the new capability. For a blank of width w with Y and Z ranging from −1 to 1, take a table at height h, then a crown cut at 45° through (w/2, −1, h). Its retained prism has volume w(h+1)²/2, new facet area √2·w(h+1), and signed offset (h−1)/√2. Tested 15 cases over three widths and five heights, comparing position, offset, cap area and volume. In the supplied 2 mm example, the observed remaining volume was 2.2500000000000004 mm³ and cap area 4.242640687119286 mm². The next index in a repeated tier fails once this cut erases F001. Edge-fraction targets and optics remain outside this implementation. [Oracle source](tests/meet_oracle.py) · [Measured rows](evidence/locked-wedge-oracle.json)

The final suite has 16 tests. It includes failed reference resolution with transactional output, original bundle verification, sub-micron display, the original independent simplex, and per-step mesh invariants. [Final verification](evidence/verification-v3.txt)
