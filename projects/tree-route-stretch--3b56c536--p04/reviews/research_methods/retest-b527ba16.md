# P04 V3 methods and implementation retest

Project ID `20261201-3b56c536-P04`. Reviewer `/root/research_methods`. First V3 review commit `b527ba16d3c0454c8152d0dcebcd18e5e95bd39e`. Final signoff project pin `b527ba16d3c0454c8152d0dcebcd18e5e95bd39e`. Common verified delivery commit `1d6b5d7bd09030d8cc46d751d062c015e33fde32`. CPython 3.12.14, Linux x86_64, Matplotlib 3.10.8. Reviewed 2026-12-02.

**PASS. Open findings: none.** I enumerated the 4×3 trees independently by progressively deleting one edge from a discovered cycle of a connected graph. Every spanning tree excludes at least one edge of each such cycle, so the branch rule covers every tree; mask deduplication avoids counting duplicates. I independently calculated routes using tree depths and parent links. The full map of 2,415 masks matched every CSV row for exact mean stretch, edge p95, maximum and preservation of every root distance.

Exactly 64 trees preserve corner-root distances. The p95 histogram over equally weighted trees is {3:16, 5:584, 7:1155, 9:636, 11:24}. Mask 16339 has mean 33/17 and p95 7, while mask 128362 has mean 35/17 and p95 5. With 17 edges the nearest-rank p95 equals the maximum, so this exact reversal is a small-grid mean-versus-worst witness. It does not establish a population ordering of sampled families on larger grids. The census CLI reproduced both archived files byte for byte; the project verifier also replayed the primary 240 trees and 60,720 routes.

The original methods approval remains valid. Final project tree `c81306c0f81ac0d49950cb1ecec8e9be1105410c` is identical at all three checked commits.

## Commands and raw observations

Fresh archived projects were the only source inputs. The exact independent programs, CLI inputs and stdout/stderr are in the adjacent version-tagged driver Markdown and log files. All invoked verification programs exited zero, with the deliberate invalid case asserted inside the P02 driver.

```sh
set -o pipefail
git -C /workspace/20261201-3b56c536 archive b527ba16d3c0454c8152d0dcebcd18e5e95bd39e -- projects/panel-rank-weighting--3b56c536--p01 projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 projects/tree-route-stretch--3b56c536--p04 _lab/batches/20261201-3b56c536/briefs/P0{1,2,3,4}.json | tar -x -C /tmp/research-v3-F9SXNr
cd /tmp/research-v3-F9SXNr/projects/tree-route-stretch--3b56c536--p04
python3 -B verify.py > /workspace/scratch/reviews/P04/research_methods/retest-b527ba16-verify.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P04/research_methods/retest-b527ba16-driver.md | env MPLCONFIGDIR=/tmp/research-v3-F9SXNr/mpl XDG_CACHE_HOME=/tmp/research-v3-F9SXNr/cache bash > /workspace/scratch/reviews/P04/research_methods/retest-b527ba16-driver.log 2>&1
for ref in b527ba16d3c0454c8152d0dcebcd18e5e95bd39e 567da97e9f5fd1e3f57ed0d079f3d75b761fab42 1d6b5d7bd09030d8cc46d751d062c015e33fde32; do git -C /workspace/20261201-3b56c536 ls-tree "${ref}:projects" tree-route-stretch--3b56c536--p04; done
```

Raw output from the independent code and the project verifier is scoped separately. The verdict applies to the tested project tree and the reported model or topology.
