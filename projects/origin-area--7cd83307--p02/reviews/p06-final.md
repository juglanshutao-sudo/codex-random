# P02 release methods retest

Reviewer /root/p06 independently tested frozen ffdbfc50 at /tmp/final-review/P02, Linux x86_64, CPython 3.12.14. experiment.py SHA-256 22ee346f893da79c4128686b1376d7749658c26536d9dbcf4b3c3260e6d3249f. **Pass for the declared deterministic cohort. Both V1 methods findings closed.**

From the frozen directory I ran these commands. Four main CSVs, both anchor CSVs and needle JSON matched the shipped content; 11 tests passed.

```sh
python3 -B surveyor.py sweep --out /tmp/p06-final2/full
diff -qr evidence/main /tmp/p06-final2/full
python3 -B surveyor.py sweep --out /tmp/p06-final2/one --seeds 1 --exponents 28 32 36 40 52 56
python3 -B surveyor.py anchors examples/needle.csv > /tmp/p06-final2/needle.json
cmp /tmp/p06-final2/needle.json evidence/needle.json
python3 -B anchor_study.py --out /tmp/p06-final2/anchors
diff -qr evidence/anchors /tmp/p06-final2/anchors
python3 -B -m unittest -v
```

The one-seed reproduction now says custom grid for all three rows, 24/12/12 pairs. The complete grid retained the prespecified endpoints and labeled the new H2-matched comparison post-hoc/descriptive. I independently keyed raw records on (family,seed,winding,offset) at offsets 2^52 and 2^56 and compared the integer total_fail flags. The late fsum and late sequential controls disagreed in 0/96 cases. Late fsum alone failed in 94, both passed in 2, early alone failed in 0. The V1 outside-cohort cancellation ring still exposes the confound (0 versus 1/2 for the two accumulators, no input drift), supporting the reason to keep the matched check. The cyclic-origin follow-up documents finite design limits and residual failures. This approval applies to the cited population and computations.
