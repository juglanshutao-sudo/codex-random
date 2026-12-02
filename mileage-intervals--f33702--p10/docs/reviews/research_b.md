# P10 · independent compatibility and audit recheck

Reviewer `/root/research_review_b` had no authorship in P10. I tested the public train, predict, audit and CSV interfaces using immutable source `0f5a101bc48eb24345849bebd87382d0e9ee7c56`. I used the actual serialized v1 evidence file from `2bd29ec78ac78332aaa3ec8c8516d4adae5cd0fc`, Linux CPython 3.12.14 and NumPy 2.3.5 for an independent SVD reference.

The UCI ZIP previously fetched by the first reviewer has SHA-256 5fc1507522b73b8050d3aa45df51eefe1b666ae5f428a5f1347b6483339f1003. Its labeled data member is identical to the copy bundled with the project. With the published year split, ID ordering, fit-only imputation and scaling, my augmented least-squares reference obtained a calibration radius of 4.550613248316857 MPG. All 151 point estimates agreed within 10⁻¹¹ MPG. Historical and future hits and MAEs were 60/62 at 1.601829824263803 MPG and 57/89 at 4.132609545662801 MPG. The original v1 file yielded the same raw points, endpoints, flags and partitions as a fresh v2 fit. All 151 v1 serving eligibilities were unknown, and the two bundles gave identical Citroën prediction JSON.

I changed 22 held-out weights in independently selected historical/future cases. The inputs included the inclusive policy boundary, the next pound outside it, ordinary extrapolation and 40,000 lb. Fit IDs, calibrated scores and parameters stayed identical. I invoked the real predict CLI in 151 separate processes, then compared each result with the row export. The historical and future cohorts respectively served 55 and 85 vehicles and abstained on 7 and 4. For every withheld case, all four served columns were empty and the service returned a null interval. Both v1 and v2 refused a single contradictory stored covered flag, and v2 also refused a wrongly stored serving status, in both summary and CSV modes. The author stress workflow covered a cohort with no issued intervals. These findings address the first review's two corrections.

A related single-field contradiction remained in this first recheck. Changing only the partition of row 312 (model year 1980) from future to historical produced a successful audit. It changed the historical metric to 61/63 and future to 56/88, and the historical breakdown then listed 1980, outside its declared date range. I reported the case before integration. See the [portable independent probe](research_b_oracle.py), which runs from any directory using a fresh temporary folder:

```sh
OPENBLAS_NUM_THREADS=1 python -B research_b_oracle.py PROJECT_PATH ORIGINAL_V1_MODEL_PATH [UCI_ZIP_PATH]
```

The third argument allows byte-checking the original archive. The NumPy requirement is for this independent probe; the project CLI used only the Python standard library.

## Final recheck

I reran the independent probe against frozen revision `c7bbf345c8fc36df4e8dd87c8f26f99bb3d77b31` with the unmodified v1 bundle and UCI ZIP. The revised reader rejected the 1980 vehicle assigned to the historical partition, invalid source IDs, cross-partition duplicate IDs and exchanges of fit/calibration IDs that contradict the seeded assignment. Both audit modes returned 2 with zero result rows for each case in both formats. A legitimate custom dataset with blank lines, noncontiguous source IDs and a different seed produced 151 audit rows successfully. The full SVD, abstention-policy and genuine-v1 compatibility checks above passed on this revision as well.

`python -B -m unittest discover -s tests -q` passed 12 tests. I regenerated `python -B support_stress.py` and `python -B sensitivity.py`; both outputs matched the stored evidence bytes. **Final verdict: both initial audit gaps and the subsequently found partition mismatch have been repaired.** The original finite-sample results reproduce and legacy serving eligibility is explicitly unknown. Historical holdout and future-year results describe these particular vehicles; they do not measure real-world adoption or accuracy for modern vehicles.
