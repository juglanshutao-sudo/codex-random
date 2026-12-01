# Development record

## V0 • Physical sheet model

The first executable spike walked 3 duplex, 2 simplex and 2 duplex pages. Starting each section on fresh stock produced five sheets and selected physical sheets 2, 4 and 5 held (3, blank), (5, blank), (6, 7). An actual empty page at position 5 made it necessary to distinguish an unoccupied verso from a page containing no rows. The spike counted sheets only; it did not preserve inherited defaults across volume moves or produce a reprintable PEF. [Spike](spike/v0.py) · [Raw run](evidence/v0.txt)

## V1 • Bound volumes and traceable jobs

Implemented whole-section ordered packing, explicit layout inheritance, independent equipment caps, selected-sheet extraction and per-side digests. The workbook's old source volume boundary shifts from after sheet 4 to after sheet 2 at a three-sheet budget. Every source page's rows and effective row gaps were compared after output parsing. A separate cut enumerator checks volume counts. Failures exercise oversized intact sections, width and vertical-gap overflow, unsupported body structures and invalid selection ranges. [Raw test run](evidence/v1-tests.txt) · [Example sheet trace](evidence/packed/sheets.csv)

Three DAISY regression files exposed a practical divergence. All raw dates include a timezone that the PEF 1.0 RNG disallows. The integration probe preserves those original files and records both the results of strict checking and the default geometry-based packing. A derivative with a normalized metadata date passes the same strict check on input and output. The 50-page fixture packs from five source volumes into three while retaining all 25 sheets. Physical embossing and operator feedback are still untested. [Integration run](evidence/v1-interop.txt)
