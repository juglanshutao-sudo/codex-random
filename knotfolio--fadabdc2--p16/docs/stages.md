# Stage record

## V0 · crossing continuity across folds

Before writing the production renderer, we isolated a 189-crossing, five-cord word with fixed 14-row leaves. A stand-alone permutation walk recorded each leaf's incoming and outgoing state. Comparing neighbors found that all 13 handoffs matched. A reset-to-setup strategy would corrupt 12 of those seams. This established the page boundary contract. Crossing legibility, print scale and undo still needed proof.

Run `python3 -B evidence/v0/seam_probe.py` and compare the output with [the retained result](../evidence/v0/result.json).

## V1 · complete workshop folio

The compiler now expands named repeated sections, validates labeled endpoints and generates an inverse starting at the actual finish. Every crossing has a plain move, cue for the top cord, lane direction and a signed ledger entry. Repeat starts and page continuations preserve section context. Per-thread TSV records every lane change and opposing identity. Both directions export physical A4 SVG and can be assembled as separate PDF runs. Input is validated before publishing a new folder. Existing nonempty folios are protected.

The original Undertow pattern ends in C D B E A, and its separately reopened inverse recovers A B C D E. Four retained leaves were rasterized from the actual assembled PDFs. Visual inspection at full page size confirmed separated underside gaps in adjacent turns, aligned letters on the IN and OUT rows, a readable cue for each hand move and identical labeled orders across the center page turn. The same endpoint appears in both progressions. A second score exercises a craft maker's described hand moves; the third movement of the returning E is its pass over A.

Run `python3 -B verify.py` for CLI, trace and algebra checks. It exercises named identity and handedness through a signed free-group observer, including the adjacent braid relation, distant commutation and a nontrivial pure braid. The 1,038-step case produces 75 leaves in each direction and verifies every SVG handoff and return crossing. It also checks invalid generators, repetitions and orders, existing output preservation, an empty braid, duplicate material colors and the reopened inverse. Run `python3 -B verify_print.py` for the installed PDF toolchain. It rasterizes fresh and retained books with Poppler and checks all 28 top-cord inks in all four books. See [the captured results](../evidence/verification.txt) and [rendered previews](../evidence/previews/all-four.png).

Current limits include fixed A4 portrait layout, 2–12 open cords, 20,000 expanded crossings, and manual physical handling. Leaf annotations use the English working vocabulary. SVG fidelity and PDF output were checked on Linux. Both the field translation and physical comfort of this folio still need a real hands-on maker trial.

## V2 · return-sheet coordinates

The independent [epsilon review](reviews/P16-epsilon.md) passed the V1 movement model and printouts, then reproduced one recovery problem. In Undertow, undo row 4 said Ebb pass 1 while its source move is make row 25 in Ebb pass 2. The two traversal counters were both valid, but the former could not locate a mark in the make book.

Every printed undo row now carries its original make row (M). The right column identifies the original make section and pass. The added `unmake/crosswalk.tsv` pairs direction-specific sheets and rows and preserves both pass numbers. Recompiling the independently usable inverse JSON still reproduces the unmaking movement ledger. A new 15-crossing, three-repeat fixture covers each original pass and a one-row final sheet. The first page of the rebuilt Undertow PDF was rasterized and read at normal size; undo 4 is labeled M 25, Ebb pass 2. All seven core tests and the PDF ink checks passed. A later independent reviewer can rerun these commands and inspect the updated exports.


## V3 · resume an interrupted braid

The comparison with Lewis's NRICH question about when bottom orders recur suggested a stronger recovery requirement. A diagram can show the correct endpoints for several different stages. Waddington also demonstrates a repeated material color, so a physical observation uses permanent letter tags. This iteration added a separate recovery CLI for a compiled score. It checks the make ledger against the independently reversible score, searches setup and every completed row, and lists all matching states. A known completed-row interval or a visible over/under pair can narrow the results. Each candidate includes the previous crossing, forward and reverse sheet/row coordinates, and the original repeat context.

Undertow reaches E D C B A after both row 10 (D over C) and row 22 (B over A). Selecting row 22 by its observed crossing produces [a portable JSON bookmark](../evidence/recovery/row-22.json). Reopening it against a new compilation regenerated [its printable A6 card](../evidence/recovery/row-22.pdf), with make sheet 2 row 23 and unmake sheet 1 row 7. The saved and fresh cards were exported to PDF, measured as 148 × 105 mm, and checked for all five cord IDs, the visible crossing and both coordinates. I inspected [the actual card raster](../evidence/recovery/row-22.png) and the revised inverse page at reading size.

The nine CLI/algebra suites include a pure double crossing with identical setup and finish but different braid state, no match, multiple matches, a selected match, an empty score, first/last positions, a page seam, contradictory observations, a corrupt ledger, a bookmark opened against a different score, a modified bookmark order, and no-clobber behavior. The print suite also reads back all 28 original row numbers in each new and retained unmake PDF, checks the reported Ebb pass-2 repair, samples the top cord colors, and checks both card PDFs. Run `python3 -B verify.py` and `python3 -B verify_print.py`. [Results](../evidence/verification.txt) · [Recovery transcript](../evidence/recovery/candidates.txt)

Matching the observed free ends and last crossing cannot certify the hidden interior of a braid. Correctly labeled cord identities, original orientation and a trusted compiled folio are required. The software and print evidence are reproducible; physical handling and independent retesting of V2/V3 are separate.
