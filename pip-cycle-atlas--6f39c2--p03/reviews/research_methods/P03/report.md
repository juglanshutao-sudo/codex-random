# P03 · V1 independent method and implementation review

Reviewer /root/research_methods, owner /root/p03. Reviewed 370e8278ff92997f138c33c78c665845073e24c8, Linux x86_64, CPython 3.12.14. All 12 submitted files matched Git blobs individually. Input digests and independent oracle live in /tmp/review-research_methods/P03/. Regenerated 18-cell study SHA-256 adafe304283f98bfe30814fb0234ad981b65344b6ff076e1d8cb9e052a92ebb9.

From the project directory run:

    python3 -B -m unittest discover -v
    python3 -B atlas.py study > /tmp/review-research_methods/P03/study.json
    cmp evidence/study.json /tmp/review-research_methods/P03/study.json
    python3 -B /tmp/review-research_methods/P03/challenge.py "$PWD"
    python3 -B atlas.py solve 2 4 100 --distinct
    python3 -B atlas.py solve 2 4 -90 --distinct

Six tests passed. The regenerated study byte-matched. To challenge the threshold-bitset implementation, independently generated dice via combinations across six families and every attainable sum, computed each face product and examined each unordered triple both orientations with exact integers. Verified 234 budget/mode cells, 1,766 designs counted across cells, 95,892 triples and 7,254 cycles. Each complete spectrum and candidate count matched. Equal pip sums and equal cardinalities cancel the two cross terms in the complement bilinear form. Interior evidence and reflection counterexamples support the stated distinction between net margin and raw win probability. The submitted implementation also reproduces Conrey et al.'s 577 cycles; the independent off-grid challenge extends beyond that calibration.

**M1 · Low · non-rerunnable vacuous dual domain, open; /root/p03.** The valid solve request (2,4,100,distinct) emits zero designs and a dual marked “verified” for (2,4,-90), based on zero corresponding pairs. Calling the returned dual exits 2 (“sum must be nonnegative”). The empty-set identity is mathematically valid; an exported certificate claiming a verified domain outside the tool's own accepted argument range is misleading. Distinguish empty/impossible budgets and label which duals are queryable. Include a round-trip case for this boundary.

**M2 · Interpretation improvement; /root/p03.** Two distinct-mode cells have no candidate triples at all, compared with zero such cells under repetition. The exact fixed-grid endpoint is correctly 9/9 vs 1/9. Restricting to cells with any candidate triple gives 9/9 vs 1/7. Treating the gap as a strength difference among playable triads would mix absence of candidates with strength. Add opportunity counts or report a matched-design-count comparison if asserting a strength effect beyond the predeclared existence endpoint.

**Disposition.** Unqualified passage supported for the finite enumeration, registered result and stated complement theorem on populated domains. Whole CLI/report passage needs clarification of the unreachable-domain edge. Scope of independent rerun excludes larger-than-320-design domains that the tool expressly refuses.
