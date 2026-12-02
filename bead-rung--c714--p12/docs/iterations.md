# Iteration record

## V0 · Can we locate the half-pitch seam?

A four-around swatch with 12 unique letters makes a mirror or off-by-one visible. The outside chart has round 1 at the base. Even-numbered rounds sit half a pitch to the right. The first worked bead walks half a pitch opposite each turn's travel. Hand-walked needle order for east was KJIL / GFEH / DCBA and for west KLIJ / FGHE / BCDA. Success requires both strings and all twelve unique cells. Used `python docs/spike.py` and saved the [raw output](evidence/v0.txt). Both matched. A larger sample and a bench-readable document were still needed.

## V1 · Follow a draft from the table to the needle

A pattern maker chooses a registered start column and travel direction on an outside chart. The compiler expands motif copies in physical working order before reversing the entire strand once. The order stores a run-length list with geometry, so its chart can be reconstructed without the source rows. A paper sheet marks ranges in physical loading order.

Ran `python bead_rung.py compile examples/tideglass.json examples/tideglass` followed by `unwind`. The sample has 288 beads, 24 rounds and 172 continuous loading runs. The [test transcript](evidence/v1-check.txt) covers the hand table, seam periodicity, changed copies, PDF/SVG/JSON rerender identity, bad lengths and existing-output handling. `pdfinfo` reopened a two-page A4 PDF. `pdftotext -layout` recovered the [printed ranges and counts](evidence/v1-sheet.txt). Opened both [page 1](evidence/sheet-1.png) and [page 2](evidence/sheet-2.png) at 1 point per pixel and inspected the eight-chip wrap, page break at 156/157, palette labels and last loading row. The [rasterized chart](evidence/preview-1.png) preserves all 24 rows and shows the offset start dots against both copies of the motif. This is a digital reconstruction. No physical swatch or blinded maker trial was performed.

The workshop references describe checking an actual strand. V1 can reconstruct an edited JSON order, but finding a missing or substituted bead in a handwritten count list still takes manual comparison. Independent V2 review remains external to the owner.

## V3 · Cross-check an observed strand and its paper instructions

Compared with the running checklist described by Wevy and beaders marking physical sections, V1's order editor required makers to calculate the impact of a miscount. Added an independent strand transcription input, inclusive paper ranges and a single-edit diagnosis. Matching the longest common prefix and suffix gives *all* equivalent deletion positions in a repeated-color run. The fixed example loses a Midnight within the first 12 beads. V1's order decoder could report only the wrong total. The [V3 run](evidence/v3-audit.txt) identifies all five equivalent positions and their bounding work cells. A brute-force oracle verifies every single-removal candidate for binary strings up to length five. Multiple edits return the earliest divergence for recounting. The checker does not infer the cause of multiple edits.

Added a three-angle orthographic [rope study](../examples/tideglass/faces.svg) using cylinder projection of each reconstructed bead's angular edges. Regenerated the sample from order alone and opened the [rasterization](evidence/faces.png). Across 24 rounds the edge cells narrow and the copper center extends around neighboring views. The same workflow regenerates the original A4 and unrolled chart byte-for-byte in the tested ReportLab environment.

Ran `python docs/prove_sample.py`. A separate Poppler reader extracts the published PDF's chips in spatial reading order, then checks every original round/column against its corresponding physical needle position. [Raw paper proof](evidence/v3-paper-proof.txt) and [tests](evidence/v3-tests.txt). This exercises the representation a maker actually reads, including both pages. Physical bead and thread behavior remains untested.

## V2 review correction · Fit the longest supported labels

An independent reviewer supplied a failing 64-character all-W title and palette name. The SVGs had estimated text width from character count, so wide glyphs extended beyond the viewport. The PDF shrank its longest palette entry into a fixed-width cell. Reproduced with 26 names of 64 Ws each. In the [initial PyMuPDF reading](evidence/v2-labels-before.txt), the SVG title right edges reached 571.23 and 568.23 in 500- and 490-unit viewports. The smallest legend text was 2.67 pt.

Replaced the title-width estimate with measured Times widths and line wrapping, with 15% space for SVG font substitution. Wrapped titles use 24 units in SVG or 20 pt in PDF. Palette names have a fixed 10 pt size. The inventory rows now grow independently and paginate, with a repeated inventory heading. Kept long unbroken names and word-separated names intact. The decoded strand and its orientation are unchanged.

Ran `python docs/check_labels.py` on the same fixture. The [new measurements](evidence/v2-labels-after.txt) show title right edges at 392.50 and 389.50, all 64 title letters, and 10 pt minimum PDF label size across four A4 pages. Visually inspected the [four-page contact sheet and both SVG headings](evidence/v2-layout.png). The second paper page carries the continued palette followed by the first loading rows. Reran the [complete suite](evidence/v2-tests.txt) and the two-page [288-bead Tideglass paper proof](evidence/v3-paper-proof.txt). The optional end-to-end layout test uses PyMuPDF. The width and character-preservation tests run with the regular product dependencies.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `f516e8c8783e6d4b057a3b8935e26328b037efce`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
