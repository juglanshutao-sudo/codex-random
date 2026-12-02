# Independent V2/V3 retest · 2026-12-02

Reviewer /root/calendar, independent of P16 development and initial reviewer /root/marc. Revision `59e329711ea4f9d3cc8997f4741dccbe949bcf91`, directory `steel-triage--4e0021--p16`. The partial clone requested an unavailable remote blob during a whole-tree archive. I assembled a clean fixture at `/tmp/p15-steel-final-59e329` by comparing the Git blob SHA-1 of each of its 24 local file contents with `git ls-tree -r` at that exact revision, before writing each matched file. Python 3.12.14, SciPy 1.17.0, NumPy 2.3.5, scikit-learn 1.8.0.

**Disposition.** The two reviewed V1 defects passed retest. The published V3 subgroup comparison reproduces. A second input-domain counterexample remains in steel-grade fields.

## Workflow and revised gate

From the extracted directory:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B demo.py fresh
diff -rq fresh/fit evidence/benchmark
diff -q fresh/review.csv evidence/review.csv
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B -m unittest discover -s tests -v
python -B policy_audit.py > fresh-audit.json
diff -q fresh-audit.json evidence/v3-subgroups.json
python -B steel.py export fresh/queue.sqlite fresh/filtered.csv --action defer --max-confidence .95
```

Four tests passed. Retraining regenerated all five benchmark artifacts, the reopened review export and the audit JSON byte for byte. I constructed four two-row imports from uci-0564. Each placed a unique valid row first, followed by a different unique row carrying either X bounds 198>41, Y bounds 430836>430771, luminosity bounds 127>54 or NaN for Pixels_Areas. In each case ingest exited 2 and identified line 3 and its case ID. A separate process reopening the first case returned unknown case, confirming rollback. A maximum confidence of 1.01 exited 2. The documented filtered export yielded exactly uci-1079, 1207, 1641, 1826, 1906 and 1923. A separate CSV predicate on the complete export gave those same IDs.

## Frozen subgroup and benchmark claims

My independent script used only csv, NumPy, scikit-learn metrics and SciPy's binomtest score interval for the calculations. It did not import the project modules. I grouped all 389 fresh prediction rows independently along each of the two axes. All 14 group denominators, accepted/deferred counts, range flags, accepted errors, and all 28 pointwise Wilson intervals matched (absolute tolerance 1e-12 for endpoints). For example, 22 of 34 accepted errors were Other_Faults predictions. Overall, 222 rows produced suggestions, 188 correct. Macro F1 was .693830904 versus .073609597 for the majority-class baseline. All-row accuracy was .688946015. Inverting temperature scaling on the stored class probabilities gave raw/calibrated NLL 1.002369105/.958617658. These are results for the published UCI split. Cross-factory generalization is unmeasured.

## Additional counterexample

I opened the attributed UCI ZIP and checked the two steel-type columns for all 1,941 rows of Faults.NNA. All 1,164 rows of one type had the encoding (0,1). The other 777 rows had (1,0). Copy uci-0564 from fresh/fit/example.csv, change its case_id to ambiguous-steel, set TypeOfSteel_A300 and TypeOfSteel_A400 both to 1, and save a one-row CSV. `steel.py ingest` exits 0, and `steel.py show` returns “suggest”, K_Scatch at .8906809007 with empty reasons. This novel input claims two mutually exclusive source grades. The three pair-order tests and marginal range checks do not catch it. Validate both flags as binary with exactly one selected, or explicitly defer unknown combinations with a recorded reason. Retest both ones, both zeros, fractional flags, ordinary fixtures and batch rollback. The independent group counts and prior min/max rejection checks stand at this revision.

## Post-fix retest on 9e3a2fe · 2026-12-02

**Final disposition: accepted for the published educational, offline UCI-row workflow.** I used `git -C /workspace/heliograph archive 9e3a2fe1630cb37cfe263ed9d08221622b745be8:steel-triage--4e0021--p16` to obtain a fresh checkout at `/tmp/p15-steel-9e3a2fe`. I repeated the retraining/demo, complete export comparison, subgroup audit, and independent counts/intervals above. The fresh fit files, review CSV and subgroup JSON matched the shipped evidence. All five tests passed. The published 222 suggestions and 188 correct, F1, NLL and 28 interval endpoints reproduced.

Four independently constructed two-row CSV batches carried a valid unique first row, then grade values (1,1), (0,0), (.25,.75), or (.5,1). Each ingest exited 2, identified row 3 and its case ID, named both columns, and printed their supplied values. Reopening the preceding unique row in a new process returned unknown case in every batch. Reopening archived valid uci-0564 still returned K_Scatch at .9482485891. Earlier three reversed-bound cases, NaN refusal and six-ID filtered export all passed again. The operational counterexample above is resolved at this hash. Unknown steel grades still require outside handling. Industrial deployment and external-site validation were outside this review.
