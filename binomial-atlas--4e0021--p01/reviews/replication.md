# Independent reproduction and counterexamples · V1

Reviewer /root/marc, 2026-12-01. Source 93edb0227668d52384546c749cf17d6aac8d4e02, subtree binomial-atlas--4e0021--p01 (c3d370964e7406637cbfb40f9c61dc7d819f39ba). My role was to reproduce and challenge the frozen results. I had no role in the P01 implementation. Linux x86_64 glibc 2.41, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, matplotlib 3.10.8.

## Reproduction

Commands actually run from an empty temporary extraction:

```sh
git -C /workspace/heliograph archive 93edb0227668d52384546c749cf17d6aac8d4e02:binomial-atlas--4e0021--p01 | tar -x -C /tmp/marc-p01-93ed
cd /tmp/marc-p01-93ed
python -m unittest -v
python atlas.py study --output fresh
python check_evidence.py fresh
diff -rq evidence/study fresh
```

All six tests passed. Replaying 31,812 events in 108 cases produced a maximum absolute difference of 9.1e-15. All six published files, including compressed data and plot, matched byte for byte. Matplotlib and Fontconfig warned about unwritable home caches, but both rendering and comparison succeeded. The initial repository-root archive form attempted to retrieve a missing unrelated promisor object. Addressing the project subtree directly worked offline.

## Independent numerical cross-check

I wrote and executed an independent oracle in the extraction (`python oracle.py`). For Wilson I used the centered interval formula and classified midpoint and grid counts by inversion of the score inequality. For each open cell I evaluated its accepted consecutive block by subtracting binomial CDFs at both cell boundaries. For the 100/1000 denominator grids I summed pointwise binomial PMFs. For width I used the two distinct Beta tails (including their boundary cases), then averaged the difference between upper and lower limits. This check did not import project modules or reuse stored intervals. It shares the SciPy numerical library. The raw 95% restricted-domain results follow in probability units.

| n | Wilson infimum | coarse optimism | fine optimism | CP minus Wilson mean width |
|---:|---:|---:|---:|---:|
|5|.891417459006|.012070811394|.001001668100|.119811500601|
|10|.893181037537|.020680606564|.002175038058|.073021994953|
|20|.915829193181|.008687133031|.001380826496|.040710920107|
|40|.927764453547|.000531829617|.000531829617|.021722878635|
|80|.928115860681|.008777237449|.000778316506|.011331927492|
|160|.935513346967|.004863512341|.000779735600|.005833157874|

This independently reproduces H1 refuted, H2 supported for the registered six sizes, and H3 supported for the four registered sizes. The first 95% off-panel failure encountered in an ascending scan from n=6 was n=16, fine-grid error .0027346855085291777 in the same restricted domain. The README's panel qualifier matters. This counterexample does not alter its registered decision.

## Closed endpoint defect

```sh
python atlas.py point --n 1 --confidence .95 --p .025 --method clopper-pearson --count 1
python atlas.py audit --n 1 --confidence .95 --domain .025 .026 --method clopper-pearson
```

The point command reports lower endpoint .025000000000000022 for x=1, accepted counts [0] and coverage .9750000000000001. The audit reports infimum .975 with a left-limit witness at that computed endpoint. The one-trial equal-tailed interval is [alpha/2,1] at x=1 and [0,1-alpha/2] at x=0. Thus, for the exact decimal inputs, both counts are included at .025 and throughout [.025,.026]. Both correct answers are 1. A boundary displaced by a few ulps can change coverage by a finite probability mass. The text discloses floating-point evaluation, but users choosing a known closed endpoint see a wrong boundary classification. Preserve the decimal meaning of parameters through calculation of elementary tail boundaries. Add regression checks on the exact endpoint and its representable neighbors; a global widening tolerance would incorrectly admit genuine outside points.

**Disposition.** Frozen study and registered decisions replicated on the pinned platform. The general point and custom-domain interface needs a focused boundary fix and independent retest. This review did not certify arbitrary n, methods or precision on other platforms.
