# Interface Ledger

How accurately must you know a material boundary before telling a quadrature rule where to split? At 140 function evaluations, supplying the exact boundary and refining around it reduced median absolute integral error from 0.001219 to 0.000002022 across 78 synthetic profiles. Moving the reported boundary by 1/1024 of the domain raised the adaptive median error to 0.00003569 for a positive shift and 0.00004142 for a negative shift. The experiment keeps the physical profile fixed when the hint moves.

## Run it

Use Python 3.10+ with its standard library. The archived results were produced with CPython 3.12.14 on Linux. From this directory:

```sh
python3 -B ledger.py case --center 0.371 --power 0.5 --budget 140
python3 -B ledger.py case --center 0.371 --power 0.5 --budget 140 --offset 0.0009765625 --trace
python3 -B ledger.py run --out reproduced
python3 -B -m unittest -v
```

The case command writes one JSON record per method in a single array. Compare `estimate` to `exact` and examine each split's `priority`. The run command recreates the entire study offline and overwrites the five named artifacts in the output directory. The tests regenerate and byte-compare all five archived files on the tested runtime. Last-bit differences are possible across math libraries.

## Protocol

On the unit interval the profile is |x−c|ᵖ plus 0.7 to the right of c. Its exact integral is [cᵖ⁺¹ + (1−c)ᵖ⁺¹]/(p+1) + 0.7(1−c). The 26 centers are (i+0.37)/32 for integers 3 through 28. The three powers are 0.25, 0.5 and 1.5. All four methods sample the same two interior Gauss–Legendre nodes on each panel. Every method uses the exact specified number of real-valued callback evaluations.

| Method | Initial boundary | Where additional calls go |
|---|---|---|
| uniform | None | Equal-width panels over the entire interval |
| aligned-uniform | Reported interface | Equal-width panels within each side. The left side receives its nearest integer share of the total, with a minimum of one panel on each side |
| adaptive | Midpoint 0.5 | The panel with the largest coarse-versus-bisected discrepancy |
| aligned-adaptive | Reported interface | The same priority rule |

Each adaptive seed panel costs six calls for one coarse estimate and two half-panel estimates. The priority is the absolute difference between the fine sum and the coarse value. Splitting reuses both child estimates and costs eight further calls. The reported integral sums all current fine estimates. Score ties favor the widest panel, then the leftmost panel. The budget is 12+8k. All four budgets and the success conditions were fixed before implementation. [Protocol and stage evidence](STAGES.md)

## Results

Median absolute errors over the same 78 cases at each budget:

| Calls | Uniform | Aligned-uniform | Adaptive | Aligned-adaptive |
|---:|---:|---:|---:|---:|
| 44 | 3.874e-3 | **1.414e-4** | 2.617e-3 | 2.157e-4 |
| 76 | 2.267e-3 | 6.228e-5 | 9.994e-5 | **2.846e-5** |
| 140 | 1.219e-3 | 2.490e-5 | 1.094e-4 | **2.022e-6** |
| 268 | 6.823e-4 | 9.405e-6 | 2.490e-6 | **1.198e-7** |

At 140 calls, aligned-adaptive beat uniform on all 78 paired cases. The ratio of their medians was 603. At p=0.25 and p=0.5, the ratios of aligned-uniform to aligned-adaptive median error were 15.0 and 12.3. All four preregistered conditions passed. At 44 calls the aligned fixed grid was more accurate in median than adaptive allocation. The profile with p=1.5 also showed a smaller incremental gain from refinement at 140 calls (2.35×).

Moving the reported interface can occasionally help by coincidence. A positive 1/1024 shift lowered the aligned-adaptive error for 8 cases and raised it for 70. The larger positive 1/128 shift lowered it for 11 and raised it for 67. The wider shift gave a smaller median error than the narrower shift in both directions. Offset magnitude alone cannot predict grid alignment. Both the shifted and the exact-hint results for all cases are available. [Paired statistics](evidence/summary.json) · [Sensitivity rows](evidence/sensitivity.csv) · [Primary rows](evidence/primary.csv)

## Auditing a result

The example at c=0.3865625, p=0.5 records each selected parent, its children’s estimates and the final active partition. Begin with the two initial intervals and replace the selected parent by its halves after each entry. A separate test reconstructs all scores from the integrand to check the selected parent. The 50-digit Decimal oracle uses repeated square roots and elementary antiderivatives to check every primary reference. The controls cover degree 0–3 polynomials, both one-point step conventions, a piecewise affine jump and a smooth oscillation with an artificial boundary. [Panel trace](evidence/trace.json) · [Control results](evidence/controls.csv) · [Executable checks](test_ledger.py)

These are deterministic results for the declared centers, profiles and jump height. The three powers share the same centers. The observations give no population confidence interval, and the nested disagreement gives no certified error bound. Function evaluations measure work for an expensive callback. Python overhead, runtime and memory were outside the endpoint. The project uses synthetic profiles with one internal boundary and binary64 arithmetic.

## Comparators and provenance

- SciPy exposes explicit trouble spots through QUADPACK's qagpe routine and reports diagnostic evaluation counts. This study isolates the information supplied by the breakpoint across four equal-call arms. [SciPy quad](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.quad.html)
- QuadGK.jl's discontinuity example records 705 versus 30 evaluations for a located step under its default tolerance-driven rule. It motivates testing the single-point step convention and auditing real callback counts here. [QuadGK worked examples](https://juliamath.github.io/QuadGK.jl/stable/quadgk-examples/)
- mpmath demonstrates splitting |sin x| at its kink and supports both Gauss–Legendre and tanh–sinh rules. This experiment holds the local rule fixed while shifting the proposed split. [mpmath integration](https://mpmath.org/doc/current/calculus/integration.html)
- NIST supplies the Gauss–Legendre rule on the canonical interval. Gonnet surveys failure modes of error estimation, motivating comparison with analytic antiderivatives. [DLMF §3.5(v)](https://dlmf.nist.gov/3.5#v) · [Gonnet (2010)](https://arxiv.org/abs/1003.4629)

The implementation and synthetic data were written for this repository. The comparator documentation informed the design. The Python standard library is the only runtime dependency.

### 精度边界与网格相位

V2 在回调前验证两个高斯节点严格位于面板内部且彼此不同。临近 1 的一至两个浮点间隔宽的面板现在给出精度限制错误，避免因为采样跳变端点造成半质量偏差。十个测试包含该反例及原始表格逐字节复现。V3 将 78 个界面移到 70 等分网格最近的边界，重新执行相同的四种算法和 140 次评估。原始约 603 倍收益在这组对照中变为 11.51 倍，均匀与界面对齐均匀算法的中位误差均为 2.48999e−5。自行运行 `python ledger.py phase-control` 可复现，研究结论只适用于所述网格相位。[分项结果](evidence/phase-control.json)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P04-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
