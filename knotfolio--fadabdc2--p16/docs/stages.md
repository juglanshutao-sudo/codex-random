# Stage record

## V0 · crossing continuity across folds

Before writing the production renderer, we isolated a 189-crossing, five-cord word with fixed 14-row leaves. A stand-alone permutation walk recorded each leaf's incoming and outgoing state. Comparing neighbors found that all 13 handoffs matched. A reset-to-setup strategy would corrupt 12 of those seams. This established the page boundary contract. Crossing legibility, print scale and undo still needed proof.

Run `python3 -B evidence/v0/seam_probe.py` and compare the output with [the retained result](../evidence/v0/result.json).

## V1 · complete workshop folio

The compiler now expands named repeated sections, validates labeled endpoints and generates an inverse starting at the actual finish. Every crossing has a plain move, cue for the top cord, lane direction and a signed ledger entry. Repeat starts and page continuations preserve section context. Per-thread TSV records every lane change and opposing identity. Both directions export physical A4 SVG and can be assembled as separate PDF runs. Input is validated before publishing a new folder. Existing nonempty folios are protected.

The original Undertow pattern ends in C D B E A, and its separately reopened inverse recovers A B C D E. Four retained leaves were rasterized from the actual assembled PDFs. Visual inspection at full page size confirmed separated underside gaps in adjacent turns, aligned letters on the IN and OUT rows, a readable cue for each hand move and identical labeled orders across the center page turn. The same endpoint appears in both progressions. A second score exercises a craft maker's described hand moves; the third movement of the returning E is its pass over A.

Run `python3 -B verify.py` for CLI, trace and algebra checks. It exercises named identity and handedness through a signed free-group observer, including the adjacent braid relation, distant commutation and a nontrivial pure braid. The 1,038-step case produces 75 leaves in each direction and verifies every SVG handoff and return crossing. It also checks invalid generators, repetitions and orders, existing output preservation, an empty braid, duplicate material colors and the reopened inverse. Run `python3 -B verify_print.py` for the installed PDF toolchain. It rasterizes fresh and retained books with Poppler and checks all 28 top-cord inks in all four books. See [the captured results](../evidence/verification.txt) and [rendered previews](../evidence/previews/all-four.png).

Current limits include fixed A4 portrait layout, 2–12 open cords, 20,000 expanded crossings, and manual physical handling. Leaf annotations use the English working vocabulary. SVG fidelity and PDF output were checked on Linux. Both the field translation and physical comfort of this folio still need a real hands-on maker trial.

## Next review

V2 and V3 await independent examination and follow-up. The owner has not issued a review verdict. In particular, compare an inverse pass, a page transition, and the physical printer margins against the stated workshop goal.
