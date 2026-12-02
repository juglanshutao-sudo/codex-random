# P02 final reproduction and counterexample review

**Revise a newly introduced deep-payload regression. Original finding P02-R1 is closed.**

Reviewed batch 20261201-2cf221aeab, commit `bab0dd95c8352c6e79703f3f67947645b3d53fc8`, via fresh `git show REV:path` extraction into a private directory. Python 3.12.14.

I replayed the original 10000000000000001.0 counterexample via stdin with two records, one main and one late. Both outputs preserved the complete numeric value as verified by a Decimal decoder. An additional array nested in an object preserved 1e-4567, the string "2e+34" and 3.456789012345678901234e+4001 on both paths. `./verify.sh` exited 0, and my independent `counter-check.py PROJECT_DIR` again matched all metrics and trace hashes in the 150 full runs and 60 transition cohorts. Adaptive H1 passed 10/10, H2 passed 0/10.

**New P02-R2.** The replacement number-preserving encoder consumes extra recursion frames per container. A valid input of roughly 1.25 KB with 600 nested arrays previously completed and now exits 1 with an unhandled RecursionError. To reproduce in the project directory (OUT must be new):

```sh
python -c 'print("{\"time\":1,\"arrival\":1,\"value\":" + "["*600 + "123.0" + "]"*600 + "}")' | python runweir.py replay - OUT
```

I executed the same input and command against the separately extracted earlier revision and observed exit 0. At the current revision the decoder accepts the input, but encode(value) terminates during its recursive generator expression. The normal study has shallow event payloads and still reproduces. Preserve the earlier accepted depth using an iterative encoder or equivalent, and translate genuine excessive nesting to the documented input diagnostic. Accept when the example round-trips without losing decimal precision and depth-limit violations fail cleanly without a committed bundle.
