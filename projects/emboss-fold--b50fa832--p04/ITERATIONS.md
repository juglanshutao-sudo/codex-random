# Development record

## V0 • Physical sheet model

The first executable spike walked 3 duplex, 2 simplex and 2 duplex pages. Starting each section on fresh stock produced five sheets and selected physical sheets 2, 4 and 5 held (3, blank), (5, blank), (6, 7). An actual empty page at position 5 made it necessary to distinguish an unoccupied verso from a page containing no rows. The spike counted sheets only; it did not preserve inherited defaults across volume moves or produce a reprintable PEF. [Spike](spike/v0.py) · [Raw run](evidence/v0.txt)

## V1 • Bound volumes and traceable jobs

Implemented whole-section ordered packing, explicit layout inheritance, independent equipment caps, selected-sheet extraction and per-side digests. The workbook's old source volume boundary shifts from after sheet 4 to after sheet 2 at a three-sheet budget. Every source page's rows and effective row gaps were compared after output parsing. A separate cut enumerator checks volume counts. Failures exercise oversized intact sections, width and vertical-gap overflow, unsupported body structures and invalid selection ranges. [Raw test run](evidence/v1-tests.txt) · [Example sheet trace](evidence/packed/sheets.csv)

Three DAISY regression files exposed a practical divergence. All raw dates include a timezone that the PEF 1.0 RNG disallows. The integration probe preserves those original files and records both the results of strict checking and the default geometry-based packing. A derivative with a normalized metadata date passes the same strict check on input and output. The 50-page fixture packs from five source volumes into three while retaining all 25 sheets. Physical embossing and operator feedback are still untested. [Integration run](evidence/v1-interop.txt)

## V2 • Namespace fidelity after regrouping

Independent V1 acceptance found a grammar-valid foreign annotation whose QName value lost its volume-scoped prefix. Reproducing the defect in pack and replace also exposed silent resolution to an identically named root prefix with a different URI. The copy now creates each section subtree under its final parent, retaining each source binding that differs from the destination, including multiple prefixes for one URI. Nested page/row overrides and their row text survive serialization and reparsing. The original regression failed on both routes, then a 12-test run passed. The augmented PEF and both generated editions passed the published Relax NG grammar, with five annotated QName resolutions matching the intended URIs. [Independent finding](reviews/acceptance.md) · [Reproduction](evidence/v2-reproduced.txt) · [Suite](evidence/v2-tests.txt) · [Grammar and namespace check](evidence/v2-schema.txt)

## V3 • Check the actual files before binding

The V1 CSV documented intended sheet placement. The new read-only `verify` command checks the PEF and ledger in the handed-off job against the operator's original source and requested sheet budget or replacement selections. It independently assigns page sides by parity, compares full row sequences and effective gaps, validates section boundaries and volume capacity, recomputes digests and reports changed volume-local addresses. The original seven-page book yields three changed addresses. Changing one trailing blank cell fails at output volume 1, sheet 1 recto. Editing only a CSV digest fails at volume 2, sheet 3. The final suite passed 16 tests. Rechecking the published DAISY 50-page example reports volumes of 10, 10 and 5 sheets, with 20 sheets changing volume-local address. This is a file-level production check; actual paper handling still needs an embosser. [Job checks](evidence/v3-job-check.txt) · [Published fixture checks](evidence/v3-interop.txt) · [Regression results](evidence/v3-tests.txt)
