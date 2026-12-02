# P02 independent reproduction and counterexamples

**Verdict: revise payload handling. H1 and H2 reproduce as reported.**

Batch 20261201-2cf221aeab, source fe17cb69b5f8c3859f72285c0071f2b7e3f31cdd. I used `git ls-tree` and `git show REV:path` to extract every project blob to a private temporary directory, and ran the commands there on Python 3.12.14. No author files were changed.

I read DESIGN.md, README.md, model.py, study.py and runweir.py. `./verify.sh` exited 0, including the 729 small-stream checks and CLI regenerations of the sample and study. `python counter-check.py PROJECT_DIR` regenerates the 50 inputs directly from their distribution specifications. It computes every cutoff independently, finds the first strict release cutoff by binary search, and tallies residency, wait, and event accounting from those release indices. All six metrics and input hashes match in all 150 full runs and 60 transition cohorts. On the changing workload the adaptive policy meets H1 in 10/10 and H2 in 0/10. No distribution-free improvement follows from those results.

**Open finding P02-R1 — record payload changes silently on both output streams.** Feed the following lines to `python runweir.py replay - NEW_DIR` with the default adaptive policy.

```jsonl
{"time":1,"arrival":1,"value":{"sample":10000000000000001.0}}
{"time":0,"arrival":2,"value":{"sample":10000000000000001.0}}
```

The program exits 0. Seq 1 in main.jsonl and seq 2 in late.jsonl both contain `"sample":1e+16`. The represented JSON number differs by one whole unit. The input contract allows JSON payloads and the output promises preservation; time and arrival keys remained exact and the study decisions are unaffected. Pass through or serialize payload numbers without losing the original value, or explicitly constrain supported numbers and fail before committing lossy output. Accept when Decimal-based semantic comparisons of both payloads succeed or the unsupported input receives a documented diagnostic and no output bundle.
