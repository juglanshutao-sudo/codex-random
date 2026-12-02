# P03 V3 methods and implementation retest

Project ID `20261201-3b56c536-P03`. Reviewer `/root/research_methods`. First V3 review commit `b527ba16d3c0454c8152d0dcebcd18e5e95bd39e`. Final signoff project pin `1d6b5d7bd09030d8cc46d751d062c015e33fde32`. Common verified delivery commit `1d6b5d7bd09030d8cc46d751d062c015e33fde32`. CPython 3.12.14, Linux x86_64, Matplotlib 3.10.8. Reviewed 2026-12-02.

**PASS at 1d6b5d7bd09030d8cc46d751d062c015e33fde32. Open findings: none.** Final project tree `fdf61af18aa5fae16b7368910d9f4a0bf76ac7ed`. Exact affine generation preserves both endpoints and coverage flags across all 120 paired raw rows of my two-size test, including location 0.1 and scale 1e−20. All twenty n=7 sign intervals now contain the target at either scale. Output exact-fraction columns permit auditing. With n=7/25 and phases 0.2/0.5, both alternate plot panels now have their correct titles and four nonempty three-point series.

On the first V3 pin, the new population comparison lost rare representable probabilities through cancellation. At n=51, phase 0.01, widths 6 and 8 it reported 0 and 1.5543e−15, despite direct binomial sums of 5.637257e−40 and 9.156107e−70. The repaired positive-mass summation agrees with independent direct binomial sums to 1e−12 relative error at widths 2, 4, 6, 8 and 10 on both reflected phases 0.01 and 0.99. Its width-10 absolute probability was 4.12006206109331e−107. A width/scale ratio of 10^600 produced finite output including expected limiting binary64 values of zero and one for shifted latent and rounded coverage, respectively.

All 84 published cells agreed within 4.47e−14 absolute against independent disjoint binomial tails. The primary model probability 0.0811319888016084 agrees with the 81/1,000 simulated hits. The calculations are about the specified quantizer and normal population. Exact lattice arithmetic and finite-precision evaluation of population probabilities are different guarantees. All original issues and the first V3 tail issue are closed.

## Commands and raw observations

Fresh archived projects were the only source inputs. The exact independent programs, CLI inputs and stdout/stderr are in the adjacent version-tagged driver Markdown and log files. All invoked verification programs exited zero, with the deliberate invalid case asserted inside the P02 driver.

```sh
set -o pipefail
git -C /workspace/20261201-3b56c536 archive b527ba16d3c0454c8152d0dcebcd18e5e95bd39e -- projects/panel-rank-weighting--3b56c536--p01 projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 projects/tree-route-stretch--3b56c536--p04 _lab/batches/20261201-3b56c536/briefs/P0{1,2,3,4}.json | tar -x -C /tmp/research-v3-F9SXNr
cd /tmp/research-v3-F9SXNr/projects/rounded-bootstrap-coverage--3b56c536--p03
python3 -B verify.py > /workspace/scratch/reviews/P03/research_methods/retest-b527ba16-verify.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P03/research_methods/retest-b527ba16-driver.md | env MPLCONFIGDIR=/tmp/research-v3-F9SXNr/mpl XDG_CACHE_HOME=/tmp/research-v3-F9SXNr/cache bash > /workspace/scratch/reviews/P03/research_methods/retest-b527ba16-driver.log 2>&1
git -C /workspace/20261201-3b56c536 archive 1d6b5d7bd09030d8cc46d751d062c015e33fde32 -- projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 | tar -x -C /tmp/research-v3fix-xrFVSt
cd /tmp/research-v3fix-xrFVSt/projects/rounded-bootstrap-coverage--3b56c536--p03
python3 -B verify.py > /workspace/scratch/reviews/P03/research_methods/retest-1d6b5d7b-verify.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P03/research_methods/retest-1d6b5d7b-driver.md | env MPLCONFIGDIR=/tmp/research-v3fix-xrFVSt/mpl XDG_CACHE_HOME=/tmp/research-v3fix-xrFVSt/cache bash > /workspace/scratch/reviews/P03/research_methods/retest-1d6b5d7b-driver.log 2>&1
for ref in b527ba16d3c0454c8152d0dcebcd18e5e95bd39e 567da97e9f5fd1e3f57ed0d079f3d75b761fab42 1d6b5d7bd09030d8cc46d751d062c015e33fde32; do git -C /workspace/20261201-3b56c536 ls-tree "${ref}:projects" rounded-bootstrap-coverage--3b56c536--p03; done
```

Raw output from the independent code and the project verifier is scoped separately. The verdict applies to the tested project tree and the reported model or topology.
