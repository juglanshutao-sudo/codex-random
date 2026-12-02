# P02 V3 methods and implementation retest

Project ID `20261201-3b56c536-P02`. Reviewer `/root/research_methods`. First V3 review commit `b527ba16d3c0454c8152d0dcebcd18e5e95bd39e`. Final signoff project pin `567da97e9f5fd1e3f57ed0d079f3d75b761fab42`. Common verified delivery commit `1d6b5d7bd09030d8cc46d751d062c015e33fde32`. CPython 3.12.14, Linux x86_64, Matplotlib 3.10.8. Reviewed 2026-12-02.

**PASS at 567da97e9f5fd1e3f57ed0d079f3d75b761fab42. Open findings: none.** The project tree is `53e77a513d049b3d89377a1679dda985c79d93da` at both this pin and the final common pin. On the first V3 pin, the sweep records and estimates were correct, but the attached protocol still declared the original single penalty, cap, and duration grid. The corrected protocol specifies all sweep levels, the capped-squared loss, the artifact condition and the tested-majority rule.

All 5,184 unique keys form the complete 3-penalty × 3-cap × 2-amplitude × 12-duration × 24-seed product. I recomputed thresholds from the per-trial indicators. Sixteen of eighteen first majorities hit the isolated noiseless prediction; the remaining two did not cross within twelve tested durations against a prediction of thirteen. These settings reuse 24 independent noise traces. They do not supply 5,184 independent error draws. An independent quadratic-time partitioner using exact fractions and independently regenerated signals matched the persistent indicator, event indicator and extra cuts on 32 pseudorandomly selected rows. All released sensitivity artifacts reproduced byte for byte.

The originally reported underflow is fixed. The one-sample fit at 1e−200 exits 2 with a representability diagnostic. A zero residual still reports 0 and the representable subnormal loss from 1e−160 still reports 1e−320. The documented nine-place measurement quantization continues to define the synthetic data model. Pending changes on the original V1 and first V3 protocol findings are closed.

## Commands and raw observations

Fresh archived projects were the only source inputs. The exact independent programs, CLI inputs and stdout/stderr are in the adjacent version-tagged driver Markdown and log files. All invoked verification programs exited zero, with the deliberate invalid case asserted inside the P02 driver.

```sh
set -o pipefail
git -C /workspace/20261201-3b56c536 archive b527ba16d3c0454c8152d0dcebcd18e5e95bd39e -- projects/panel-rank-weighting--3b56c536--p01 projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 projects/tree-route-stretch--3b56c536--p04 _lab/batches/20261201-3b56c536/briefs/P0{1,2,3,4}.json | tar -x -C /tmp/research-v3-F9SXNr
cd /tmp/research-v3-F9SXNr/projects/burst-or-step--3b56c536--p02
python3 -B verify.py > /workspace/scratch/reviews/P02/research_methods/retest-b527ba16-verify.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P02/research_methods/retest-b527ba16-driver.md | env MPLCONFIGDIR=/tmp/research-v3-F9SXNr/mpl XDG_CACHE_HOME=/tmp/research-v3-F9SXNr/cache bash > /workspace/scratch/reviews/P02/research_methods/retest-b527ba16-driver.log 2>&1
git -C /workspace/20261201-3b56c536 archive 1d6b5d7bd09030d8cc46d751d062c015e33fde32 -- projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 | tar -x -C /tmp/research-v3fix-xrFVSt
cd /tmp/research-v3fix-xrFVSt/projects/burst-or-step--3b56c536--p02
python3 -B verify.py > /workspace/scratch/reviews/P02/research_methods/retest-567da97e-verify.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P02/research_methods/retest-567da97e-driver.md | env MPLCONFIGDIR=/tmp/research-v3fix-xrFVSt/mpl XDG_CACHE_HOME=/tmp/research-v3fix-xrFVSt/cache bash > /workspace/scratch/reviews/P02/research_methods/retest-567da97e-driver.log 2>&1
for ref in b527ba16d3c0454c8152d0dcebcd18e5e95bd39e 567da97e9f5fd1e3f57ed0d079f3d75b761fab42 1d6b5d7bd09030d8cc46d751d062c015e33fde32; do git -C /workspace/20261201-3b56c536 ls-tree "${ref}:projects" burst-or-step--3b56c536--p02; done
```

Raw output from the independent code and the project verifier is scoped separately. The verdict applies to the tested project tree and the reported model or topology.
