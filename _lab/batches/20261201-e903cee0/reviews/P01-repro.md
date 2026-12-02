# Bloom Orchard independent reproduction and counterexample

**Disposition: pass for the stated deterministic study.** Reviewer `/root/p09` did not implement or edit P01. Reviewed `20261201-e903cee0-P01`, commit `012e55af5dac2289aa95a50d781b9555ca1f7664`, under Linux with CPython 3.12.14. Materialized every project blob from `git ls-tree -r 012e55a:bloom-orchard--e903cee0--p01` using `git cat-file blob HASH` in an isolated temporary directory.

```sh
python -m unittest discover -s tests -v
python bloom_orchard.py study --output /tmp/review-p09/out1
diff -ru evidence /tmp/review-p09/out1
sha256sum evidence/*
```

Four tests passed. The three regenerated files matched byte for byte. Raw CSV SHA-256 was `cb2061cbd2cc551a2aee40c233093f4a15476f71037f433b79cdfb7800cced68`. All 240 rows regenerated. The paired 64-bit uniform-minus-flat difference was 0.9429931640625 percentage points, skew-minus-uniform was 24.29046630859375, and the primary finite-model deviation was 0.37223613870853156. These agree with the stated hypotheses.

For a counterexample I reduced the filter to 64 bits and the query stream to 64 absences, keeping keys and salts paired. I searched salts starting at zero for a reversal, so this is an existence demonstration only.

```python
from bloom_orchard import Layout, trial, word_stream
for seed in range(50):
    m, q = word_stream('present', 8, seed), word_stream('absent', 64, seed)
    counts = [trial(Layout(64, w, 3), m, q)['false_positives'] for w in (64, 16)]
    if counts[1] < counts[0]:
        print(seed, counts)
        break
```

Observed `1 [2, 1]`. One blocked filter outperformed the flat filter on this finite query set. The README anchors its result to generated data and specific geometries. No correction is required. This reproduction evaluates bitmap outcomes and model predictions, leaving runtime caching effects unmeasured as declared.
