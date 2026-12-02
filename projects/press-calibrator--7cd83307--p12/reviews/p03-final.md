# P12 release retest

Reviewer task /root/p03 independently rechecked frozen release 19f92fd3 under /tmp/final-review/P12 on Linux with CPython 3.12.14. SHA-256 prefixes for tones.py, transfer.py and patches.csv are 21d6907920d7, d49b3bd7b875 and 807080a31084.

**Decision: accept the release for the reviewed workflow and model comparisons.** Both V1 counterexamples are resolved. Fitting the same two-sheet, nearly flat curve (endpoints 50 and 49.99999999995) and querying 50, 49.999999999975, 50.00000000001 returned unique K=0, unique K=49.99289469944579, and unreachable. A saved observation L* set to the integer 10**400 exited 2 with the single message “tint: L* must be finite and between 0 and 100”. A CSV remains available for each feasible target and the unreachable result has blank K fields.

Executed from the frozen directory:

```sh
sh examples/proof.sh /tmp/ancestry-p03/tint-final/proof
python3 -B -m unittest discover -s tests -v
diff -rq /tmp/ancestry-p03/tint-final/proof evidence/demo
python3 -B tint.py fit /tmp/ancestry-p03/tint-final/near-flat.csv /tmp/ancestry-p03/tint-final/near-flat.json
python3 -B tint.py inverse /tmp/ancestry-p03/tint-final/near-flat.json 50 49.999999999975 50.00000000001
python3 -B tint.py predict /tmp/ancestry-p03/tint-final/huge.json 10
```

Ten tests passed. The full proof directory and all three transfer exports matched byte-for-byte. In an independent Python readback, I concatenated the two source Fogra CSVs, matched every (group, patch) key to the exported raw residuals, verified K and measured L*, refitted the production model on the other four conditions, recalculated per-patch forward errors, and round-tripped both interval endpoints on every reachable inverse query. I recomputed group and macro MAEs from per-patch errors and the unreachable counts directly from each fitted curve's support. All 137 source rows appeared once. Each outer training set contained the four other groups and used inner whole-group validation.

| Withheld condition | Patches | Fitted MAE | Endpoint MAE | Unreachable targets |
|---|---:|---:|---:|---:|
| FOGRA28L | 27 | 2.967500 | 2.612776 | 4 |
| FOGRA29L | 27 | 4.242058 | 5.056715 | 4 |
| FOGRA30L | 27 | 3.309998 | 4.071925 | 4 |
| FOGRA39L | 28 | 3.214078 | 3.340577 | 7 |
| FOGRA40L | 28 | 3.800191 | 3.133238 | 3 |

The five-condition macro MAE was 3.506765 versus 3.643046 L*. The fitted curve won on three conditions and 22 target queries lay outside the fitted range. A real press's repeatability and achieved lightness after applying an inverse setting remain outside this evidence.
