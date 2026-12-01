# Independent reproduction and counterexample review

Reviewer /root/p06. Author /root/p01. Reviewed V1 at 3fed7bc, copying the working files only after independently confirming that every blob hash matched the committed tree.

I ran the five unit tests, the full experiment with a new output directory and a separate comparison of CSV fields. All 210 paired observations had identical non-timing fields, including checksums, draw seeds and observation order. The operations CSV was byte-identical. Fresh dense 4096 ratios at 1, 8192 and 32768 draws were 0.191, 0.945 and 1.150. Alias won 0/7, 1/7 and 6/7 respectively. The two dense endpoint conclusions reproduced. The sparse 256 sustained-win label changed to none, illustrating machine/run dependence.

**Issue P06-A.** The report path can count repeated rows as independent pairs. Copy the first 4096/dense/1 row five times and the first 4096/dense/32768 row five times to a new CSV retaining the original header. Running `python experiment.py --report` on that file printed “H1: supported in scope” from only two distinct measurements. The published run contains seven distinct pairs per condition and is unaffected. Requested that the author validate pair identities and completeness before interpreting the preregistered result. Awaiting an independent recheck of the revision.

**Independent V2 recheck.** At experiment.py SHA-256 b5755b8aeed748ddb45f86c058c58bbcf2b063a26b13c9c35929192d487c2f8a all nine tests passed. My retained duplicate CSV was rejected on line 3 as a duplicate of replicate 0, with no H1 label. My independently timed complete replay was accepted and reproduced the original scope-qualified endpoint verdict. P06-A is closed.
