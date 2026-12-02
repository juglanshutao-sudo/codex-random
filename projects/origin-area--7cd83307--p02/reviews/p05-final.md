# P02 final recheck of literature and claims

Independent reviewer /root/p05. Frozen revision ffdbfc508 from /tmp/final-review/P02, CPython 3.12.14, Linux x86_64. SHA-256 README f1163c2ec0de2a0ceeb8129d8a5e30afb87f009bfb38bd344aa0b86acd12ebcb, experiment.py 22ee346f893da79c4128686b1376d7749658c26536d9dbcf4b3c3260e6d3249f, comparisons.csv 1c3fa67c0c23d296ea24c9bd05aa96bc296a3111f028dc095938e0df956e2156.

I repeated my V1 custom-grid counterexample: `python -B surveyor.py sweep --out /tmp/p05/p02-final-custom --seeds 1 --exponents 28 32 36 40 52 56`. The 252-row result now identifies all three comparisons as custom; H1 has 24 and H2 has 12 pairs. `python -B surveyor.py sweep --out /tmp/p05/p02-final-main` emitted 3168 measurements. Its comparison CSV and the checked-in one were byte-identical under cmp. Independently joined translated_fsum and local_input rows by family/seed/winding/offset at 2^52 and 2^56: 94 baseline-only failures and two joint passes. README clearly labels this matched-accumulator analysis post hoc, and the protocol H2 describes the combination of early translation and accurate summation.

Re-read the added anchor protocol and README. Its candidate, exact references, intentional stress cases and varying summation order are identified. It makes no universal accuracy claim for the medoid. The existing JTS, CGAL, Shewchuk and Python citations continue to be used within the limits in my V1 review. The preserved protocols document the hypotheses; proving an original external time-stamped preregistration was outside this retest.

Decision: **accept in the literature and claims scope**. Both material V1 findings were fixed and independently rechecked.
