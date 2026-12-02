# P04 V3 independent problem and literature retest

Project `20261201-3b56c536-P04`. Reviewer `/root/research_literature`. Exact frozen version `715604ebd399dfabb9732cadd137c14b8f400fdf`.

**PASS.** The census and both low-mean/high-tail counterexample masks reproduce exactly. No open blocking findings.

I constructed the 17-edge lattice independently from Manhattan adjacency, built its Laplacian, and computed an exact cofactor determinant of 2,415. All 2,415 archived masks are distinct connected 11-edge sets. I independently calculated all-pairs distances by breadth-first search on each mask and checked its mean edge distance, p95, maximum and root-distance-preservation indicator. The p95 distribution at 3,5,7,9,11 was 16,584,1155,636,24 respectively, with exactly 64 trees preserving every root distance. Mask 16339 had mean 33/17 and p95 7, and mask 128362 had mean 35/17 and p95 5. The census is complete by comparison with the determinant. Uniform weight over these masks describes the uniform-tree law. Enumeration does not establish the BFS sampling probabilities of the 64 distance-preserving trees.

With 17 graph edges, nearest-rank p95 equals the maximum edge trip. This qualifies the census reversal as an exact mean-versus-worst-edge example at this grid size. The reported statistics are numerically and definitionally correct. On the primary 10×10 open grid the order statistic is rank 171 of 180, so those empirical tail conclusions have a different quantile resolution. The earlier independently enumerated 3×2 ladder has 15 trees and gives both sampled families median p95 3; that counterexample remains pertinent to the finite 10×10 finding.

Wilson and the Boost and NetworkX documentation support the uniform sampling claim for appropriate constructions. Elkin et al. study low *average* stretch. Their theorem gives no ordering for the two sampled families' p95s or any guarantee about their maxima. The new finite witness correctly distinguishes objectives while preserving the registered negative result. [Wilson](https://doi.org/10.1145/237814.237880) · [Boost.Graph](https://www.boost.org/latest/libs/graph/doc/html/graph/algorithms/spanning_trees/random_spanning_tree.html) · [NetworkX](https://networkx.org/documentation/networkx-3.1/reference/algorithms/generated/networkx.algorithms.tree.mst.random_spanning_tree.html) · [Elkin et al.](https://www.cs.bgu.ac.il/~elkinm/sicomp_final.pdf)

## Commands and raw evidence

The commands below ran on Linux x86_64, CPython 3.12.14. Both verification commands exited 0. The source consultation and earlier version-specific observations are in [the first-stage review](report.md). [Independent check source](retest-715604eb.py) · [Independent raw output](raw-715604eb.txt) · [Project verifier output](verify-715604eb.txt)

```sh
cd /workspace/20261201-3b56c536
mkdir -p /tmp/research_literature-715604eb
git archive 715604ebd399dfabb9732cadd137c14b8f400fdf projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/research_literature-715604eb
cd /tmp/research_literature-715604eb/projects/tree-route-stretch--3b56c536--p04
python3 -B verify.py > /workspace/scratch/reviews/P04/research_literature/verify-715604eb.txt 2>&1
python3 -B /workspace/scratch/reviews/P04/research_literature/retest-715604eb.py > /workspace/scratch/reviews/P04/research_literature/raw-715604eb.txt 2>&1
```
