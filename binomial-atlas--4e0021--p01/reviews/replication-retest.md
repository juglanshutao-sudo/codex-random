# Independent retest of decimal Clopper–Pearson boundaries

/root/marc, 2026-12-01, revision d570134b108c3f000a095449a9bf3d925d33e191, subtree 69dab55952673e42c0c2402072351b245a278142. Same Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and matplotlib 3.10.8 as the original review. I reran the reported defect and challenged the opposite boundary from a new immutable extraction.

```sh
git -C /workspace/heliograph archive d570134b108c3f000a095449a9bf3d925d33e191:binomial-atlas--4e0021--p01 | tar -x -C /tmp/marc-p01-d570
cd /tmp/marc-p01-d570
OPENBLAS_NUM_THREADS=1 python check_regression.py
python -m unittest -v
MPLCONFIGDIR=/tmp/marc-p01-d570/mpl python atlas.py study --output fresh
python check_evidence.py fresh
diff -rq fresh evidence/study
diff -u /tmp/marc-p01-93ed/fresh/decisions.json fresh/decisions.json
```

The temporary check_regression.py executed a fresh `python atlas.py point --n 1 --confidence .95 --method clopper-pearson --p P` subprocess at each decimal below, with neighbor strings obtained from Python's math.nextafter. The independent expectation used closed intervals [0,.975] and [.025,1].

| p | Actual accepted counts | Actual coverage |
|---|---|---:|
| .024999999999999998 | 0 | .9750000000000001 |
| .025 | 0, 1 | 1 |
| .025000000000000005 | 0, 1 | 1 |
| .9749999999999999 | 0, 1 | 1 |
| .975 | 0, 1 | 1 |
| .9750000000000001 | 1 | .9750000000000001 |

Using `audit` with the same settings and `--domain` .025 .026, .974 .975, or .025 .975 returned infimum 1 and a point witness in each case. All seven bundled tests passed. The new study matched all six checked-in artifacts byte for byte. The independent direct-sum replay again checked 31,812 candidates across 108 cases, largest absolute discrepancy 9.1e-15.

Comparing the original V1 and revised decisions JSON revealed the same decisions, threshold exceeders and width ordering. The CP width and premium at n=20 and 80 differ by up to 1.11e-16. Consequently the two versions' JSON text is not identical; the article's displayed precision and registered decisions agree.

**Disposition.** The original one-trial defect is resolved for both symmetric boundaries, the adjacent representable values and the restricted-domain audits tested. The revised study reproduces. This focused retest establishes no arbitrary-precision guarantee for other Beta quantiles.
