# P04 methods and implementation review

Project ID `20261201-3b56c536-P04`. Reviewer `/root/research_methods`. Immutable commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`. First review, 2026-12-01. CPython 3.12.14, Linux 6.18.64 x86_64. Matplotlib 3.10.8 for figure inspection.

**PASS for methods and implementation.** No open finding.

Wilson's last-exit procedure follows the surviving path once a walk reaches the existing tree. BFS shuffles each dequeued cell's neighbors before first discovery. This BFS randomization need not be uniform over shortest-path trees. Endpoint sets are the same for both families, and independent method-tagged seeds align replicate indices without implying shared random numbers. All local graph edges are eligible, so there is no screening by observed stretch. Each tree supplies a single upper-tail statistic using the nearest-rank convention.

For a 3×2 open rectangle, I enumerated all connected five-edge subsets independently and identified 15 spanning trees. I also enumerated all 576 combinations of vertex-neighbor orders and found exactly three BFS trees. A public CLI run of 4,096 replicates per method visited precisely those respective supports. The empirical total-variation distances from the independently calculated probability laws were 0.02404 for Wilson and 0.01367 for BFS. The median edge p95 was 3 versus 5 on this rectangle, the reverse of the 10×10 open case. This finite diagnostic checks both samplers and gives a concrete topology limitation. A disconnected input reported component sizes [2, 2], returned 2 and created no public output.

Recomputation from all primary route records gave 60 distinct replicate indices in every grid/method cell, 17,100 rows per method in open and 13,260 in perforated. The within-tree edge 95th-percentiles yielded medians 19 versus 15 on both grids. Every one of the 10,920 BFS root controls had numerator equal to denominator. The released PNG identifies the plotted endpoints and distinguishes the short graph edge from the long retained-tree path. This supports rejection on those masks and roots. Overlapping endpoint types represent different questions and cannot be pooled into independent journeys.

Boost and NetworkX describe uniform spanning-tree laws or related samplers. The low-average-stretch paper concerns a different optimization target. Exact enumeration on a small grid tests algorithmic behavior independently. The study's two fixed grids do not supply population guarantees.

## Commands and raw evidence

I used an isolated git archive and read the assigned frozen brief, README, model/CLI code and protocol. No project source was changed. The study output directories are outside the archive's project directories.

```sh
git -C /workspace/20261201-3b56c536 archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 -- projects _lab/batches/20261201-3b56c536/briefs/P0{1,2,3,4}.json | tar -x -C /tmp/research-methods-UpeFfc
cd /tmp/research-methods-UpeFfc/projects/tree-route-stretch--3b56c536--p04
python3 -B study.py --out /tmp/research-methods-UpeFfc/p04-run > /workspace/scratch/reviews/P04/research_methods/command1.log 2>&1
python3 -B verify.py > /workspace/scratch/reviews/P04/research_methods/command2.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P04/research_methods/independent.md | bash > /workspace/scratch/reviews/P04/research_methods/independent.log 2>&1
```

All top-level commands exited 0, including the independent drivers that asserted intentional invalid-input exit codes. Each redirected file preserves raw stdout and stderr. The independent Markdown files contain executable command bodies and inputs. The author verifier was used as a reproduction check alongside the independent experiments.
