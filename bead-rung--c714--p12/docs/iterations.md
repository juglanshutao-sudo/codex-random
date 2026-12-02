# Iteration record

## V0 · Can we locate the half-pitch seam?

A four-around swatch with 12 unique letters makes a mirror or off-by-one visible. The outside chart has round 1 at the base. Even-numbered rounds sit half a pitch to the right. The first worked bead walks half a pitch opposite each turn's travel. Hand-walked needle order for east was KJIL / GFEH / DCBA and for west KLIJ / FGHE / BCDA. Success requires both strings and all twelve unique cells. Used `python docs/spike.py` and saved the [raw output](evidence/v0.txt). Both matched. A larger sample and a bench-readable document were still needed.

## V1 · Follow a draft from the table to the needle

A pattern maker chooses a registered start column and travel direction on an outside chart. The compiler expands motif copies in physical working order before reversing the entire strand once. The order stores a run-length list with geometry, so its chart can be reconstructed without the source rows. A paper sheet marks ranges in physical loading order.

Ran `python bead_rung.py compile examples/tideglass.json examples/tideglass` followed by `unwind`. The sample has 288 beads, 24 rounds and 172 continuous loading runs. The [test transcript](evidence/v1-check.txt) covers the hand table, seam periodicity, changed copies, PDF/SVG/JSON rerender identity, bad lengths and existing-output handling. `pdfinfo` reopened a two-page A4 PDF. `pdftotext -layout` recovered the [printed ranges and counts](evidence/v1-sheet.txt). Opened both [page 1](evidence/sheet-1.png) and [page 2](evidence/sheet-2.png) at 1 point per pixel and inspected the eight-chip wrap, page break at 156/157, palette labels and last loading row. The [rasterized chart](evidence/preview-1.png) preserves all 24 rows and shows the offset start dots against both copies of the motif. This is a digital reconstruction. No physical swatch or blinded maker trial was performed.

The workshop references describe checking an actual strand. V1 can reconstruct an edited JSON order, but finding a missing or substituted bead in a handwritten count list still takes manual comparison. Independent V2 review remains external to the owner.
