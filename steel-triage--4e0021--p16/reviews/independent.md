# V1 independent workflow, source and model review · 2026-12-01

Reviewer /root/marc. I did not build Steel Triage. I extracted steel-triage--4e0021--p16 from 93edb0227668d52384546c749cf17d6aac8d4e02 (tree 1d4e3279bcab289857c351acb4bc576c7e10c4b9) into /tmp/marc-p16-93ed. Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0, SQLite 3.53.1. Scope included source row labels, actual training, disjoint splits, gate, persisted override and exported queue, and input errors.

## Training and source

```sh
git -C /workspace/heliograph archive 93edb0227668d52384546c749cf17d6aac8d4e02:steel-triage--4e0021--p16 | tar -x -C /tmp/marc-p16-93ed
cd /tmp/marc-p16-93ed
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python demo.py fresh > demo-review.json
diff -rq fresh/fit evidence/benchmark
diff -q fresh/review.csv evidence/review.csv
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest discover -s tests -v
sha256sum data/uci-steel.zip
```

All five fitted artifacts and the reopened 12-row demonstration CSV matched byte for byte. All three tests passed. The UCI archive SHA-256 was cb8eb9859198b63f053e443513036b401746fa517ef58bd17c846c6741c93919. I inspected Faults27x7_var and Faults.NNA from the archive and the UCI record. The reported authors, CC BY 4.0 license, 1,941 rows, seven labels, 27 predictors and source spelling K_Scatch agree. [UCI dataset](https://archive.ics.uci.edu/dataset/198/steel%2Bplates%2Bfaults)

I ran a separate NumPy/SciPy replay (`OPENBLAS_NUM_THREADS=1 python oracle.py` in the extraction, without importing steel.py). I split UCI columns 27/7, converted row IDs back to one-based dataset rows, asserted unique membership for all 1,941 IDs and verified every split label against its one-hot source row. No duplicate 27-feature vectors were present. Means, standard deviations and limits reconstructed from the 1,067 fitting IDs agreed within reduction-order precision. Reading train() confirmed that the other 291/194/389 IDs were used for temperature/policy/test respectively. Test IDs matched the prediction export exactly. All seven probabilities on every test row agreed with independent softmax to 1e-14.

Temperature 1.2484672210822545 reduced calibration NLL from .8470333604 to .8318447054 and test NLL from 1.0023691049 to .9586176584. At cutoff .5698190832, the policy retained 114 (97 correct), with four outside training range. Scanning policy cutoffs reproduced the maximal feasible coverage. The held-out test retained 222 (188 correct), with 11 outside training range. These measured decisions are credible on this pinned row split. They do not measure cross-factory transfer.

## Override and audit

I reopened fresh/queue.sqlite in separate CLI processes, read uci-0564, submitted `review fresh/queue.sqlite uci-0564 --revision 0 --label Stains --note "Independent inspection, sample only."`, then submitted a competing Pastry decision at stale revision 0. The second process exited 2 with a stale-revision message. Reopened prediction was unchanged. Revision 1, the note and Stains appeared in history. The separate export held model_label K_Scatch, top probability .9482485891, review_label Stains, the note and the original model fingerprint. This is a simulated workflow action, not a ground-truth correction.

## Reproduced failures

1. **Contradictory geometry receives a confident suggestion.** Copy uci-0564 from fresh/fit/example.csv, change the case ID to inverted-geometry, and swap only X_Minimum and X_Maximum (now 198 and 41). Run `python steel.py ingest fresh/queue.sqlite fresh/fit/model.json inverted.csv`, then `python steel.py show fresh/queue.sqlite inverted-geometry`. It inserted the case, returned suggest K_Scatch at .9479968208, and recorded empty reasons and range flags. Every original UCI row obeys both X and Y minimum ≤ maximum. Independent marginal checks cannot catch the reversal. Reject such impossible relationships during import, or explicitly defer with a recorded reason. Validate against source-compatible invariants and test that bad rows cannot produce an unqualified suggestion.
2. **Filtering is unclear in the quick workflow.** The README describes using export to filter by action/confidence; `python steel.py export fresh/queue.sqlite filtered.csv --action defer` exits 2 because export takes only two positional arguments. Document an actual CSV-reader filtering command or support the advertised CLI filters. The full CSV export works.

**Disposition.** The pinned training, reported label taxonomy, calibrated gate on genuine test rows, demonstrated persistence and ordinary export are reproducible. Hold general input-gate acceptance for the geometry fix and targeted retest. The review did not certify operational safety, arbitrary database corruption recovery or performance on a different source.
