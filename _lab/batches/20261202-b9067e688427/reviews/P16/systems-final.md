# P16 independent final engineering review

**Verdict: PASS.** Reviewed revision `23f7e05525db2329aa516aa441a0bbfab2e1ddeb`, including the exact-wire CLI, independent trace reader and original recurrence tests.

The V1 probe still demonstrates the legacy numeric wire’s JavaScript rounding at 1152921504606846977. The revised README supplies an explicit compatible path. I executed the complete Node → Python --exact-json → Node exchange for index 2¹²⁸, modulus 1152921504606846979 and answer 1152921504606846977. Node preserved all integer leaves as decimal strings and verified the 129 parity choices using BigInt. The independent 45-case companion-matrix panel passed again.

On a new signed-coefficient, wide-modulus recurrence, authentic exact-format output replayed against the original input. I left its final scalar untouched, replaced the second-round bit by boolean true, then separately modified the remaining index and narrowed its denominator array. All three mutations failed with exit 1 and precise round/field diagnostics. A changed external input index also failed. The shipping suite covers both encodings and product-coefficient mutations. From this review directory run `python -B systems-final-probe.py PROJECT`. [Reviewer probe](systems-final-probe.py) · [Observed rejection messages](systems-final-probe.txt) · [CLI, Node and matrix results](systems-final-regression.txt)

**Remaining scope.** Binary64 JSON consumers must select exact mode for full precision. Products use ordinary quadratic convolution. Replay loads the submitted trace into memory, and both writer and reviewer call the same terminal remainder helper; the reader independently reconstructs and checks every intermediate polynomial product, and the separate companion-matrix oracle checks the scalar.

Signed by the independent systems reviewer, 2026-12-03.
