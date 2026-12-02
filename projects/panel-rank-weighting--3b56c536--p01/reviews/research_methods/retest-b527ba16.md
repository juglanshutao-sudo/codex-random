# P01 V3 methods and implementation retest

Project ID `20261201-3b56c536-P01`. Reviewer `/root/research_methods`. First V3 review commit `b527ba16d3c0454c8152d0dcebcd18e5e95bd39e`. Final signoff project pin `b527ba16d3c0454c8152d0dcebcd18e5e95bd39e`. Common verified delivery commit `1d6b5d7bd09030d8cc46d751d062c015e33fde32`. CPython 3.12.14, Linux x86_64, Matplotlib 3.10.8. Reviewed 2026-12-02.

**PASS. Open findings: none.** Counts of optimal orders, counts by first candidate and the range of Kendall distances to truth agreed across 64 CLI fits. My oracle directly enumerated all permutations for 32 panels, including reversed ballot pairs and asymmetric group sizes, with 3–6 candidates. For symmetric profiles, the expected full family sizes were 6, 24, 120 and 720, split evenly by head. At n=6 the distance range was [0,15].

All 480 held-out rows expose both extrema and optimal counts. The imbalanced shared-prototype group method showed distance ambiguity in 63 of 120 profiles. Its mean possible distance spans 1.158333–1.858333, below even the ballot method's mean minimum of 2.341667. Its paired top-choice credit gain remains 11/60. The independent-prototype imbalanced control gives −17/80. The secondary distance statement concerns the possible mean distances over these particular seeds. It does not imply uniquely recovered rankings.

The original methods approval remains valid. Final project tree `b9681ed5f1e7194e0242253eb016dc078910f6c4` is identical at all three checked commits.

## Commands and raw observations

Fresh archived projects were the only source inputs. The exact independent programs, CLI inputs and stdout/stderr are in the adjacent version-tagged driver Markdown and log files. All invoked verification programs exited zero, with the deliberate invalid case asserted inside the P02 driver.

```sh
set -o pipefail
git -C /workspace/20261201-3b56c536 archive b527ba16d3c0454c8152d0dcebcd18e5e95bd39e -- projects/panel-rank-weighting--3b56c536--p01 projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 projects/tree-route-stretch--3b56c536--p04 _lab/batches/20261201-3b56c536/briefs/P0{1,2,3,4}.json | tar -x -C /tmp/research-v3-F9SXNr
cd /tmp/research-v3-F9SXNr/projects/panel-rank-weighting--3b56c536--p01
python3 -B verify.py > /workspace/scratch/reviews/P01/research_methods/retest-b527ba16-verify.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P01/research_methods/retest-b527ba16-driver.md | env MPLCONFIGDIR=/tmp/research-v3-F9SXNr/mpl XDG_CACHE_HOME=/tmp/research-v3-F9SXNr/cache bash > /workspace/scratch/reviews/P01/research_methods/retest-b527ba16-driver.log 2>&1
for ref in b527ba16d3c0454c8152d0dcebcd18e5e95bd39e 567da97e9f5fd1e3f57ed0d079f3d75b761fab42 1d6b5d7bd09030d8cc46d751d062c015e33fde32; do git -C /workspace/20261201-3b56c536 ls-tree "${ref}:projects" panel-rank-weighting--3b56c536--p01; done
```

Raw output from the independent code and the project verifier is scoped separately. The verdict applies to the tested project tree and the reported model or topology.
