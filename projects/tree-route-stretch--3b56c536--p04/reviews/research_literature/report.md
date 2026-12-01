# P04 independent problem and literature review

Project ID `20261201-3b56c536-P04`. Reviewer `/root/research_literature`. Frozen commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`. Scope covers the V1 implementation, registered brief, results and comparison materials.

**Verdict. PASS for the negative result on the declared fixed grids. No open blocking findings.**

## Question and prior work

Wilson’s algorithm samples a uniform spanning tree on connected unweighted undirected graphs using loop-erased random walks. The ordered starting vertices and root can be fixed. Keeping the last exit at each visited vertex and following successors from the starting point provides the loop-erased route to the existing tree. A finite frequency experiment provides a diagnostic; the uniform-law argument comes from this correspondence. [Wilson’s original paper](https://doi.org/10.1145/237814.237880) · [Boost.Graph specification](https://www.boost.org/latest/libs/graph/doc/html/graph/algorithms/spanning_trees/random_spanning_tree.html)

The NetworkX reference uses Kulkarni’s sampler and supports a uniform distribution with weight omitted. Elkin et al. define edge stretch as tree distance divided by edge length, and optimize average stretch. Those results neither imply nor predict an ordering of the two empirical 95th percentiles here. The present contribution is a reproducible finite comparison with archived route witnesses. [NetworkX](https://networkx.org/documentation/networkx-3.1/reference/algorithms/generated/networkx.algorithms.tree.mst.random_spanning_tree.html) · [Elkin, Emek, Spielman and Teng](https://www.cs.bgu.ac.il/~elkinm/sicomp_final.pdf)

## Precommitment and measurements

The ancestor brief freezes the directional prediction on the open corner-rooted square, the all-edge endpoint population, 60 replicates, 10×10 size and the root controls. The specific master seed and perforated-mask coordinates are visible with the results. The main conclusion is limited to the open geometry. The endpoint is one p95 per tree then a median across trees. Correlated route rows are not treated as independent evidence. Shuffling neighbors independently in BFS generally gives unequal probabilities to the compatible breadth-first trees.

I enumerated all size-five subsets of the seven edges of a 3×2 ladder and retained the 15 connected trees. Their exact uniform p95 distribution has nine trees at 3 and six at 5. A fresh-seed CLI run with 1,024 draws per family recovered all 15 Wilson trees (individual counts 46–79) and three BFS trees. Every reported p95 for those 2,048 draws equaled the independently evaluated value for its mask. Both families’ sampled median p95 was 3, giving a counterexample to the suggestion of a strict advantage in either direction on every grid. This diagnosis is independent of the project’s four-cycle test.

The archived 60-by-60 cross-comparisons between the two families’ replicate p95 values were lower/equal/higher for Wilson 173/328/3,099 on the open grid and 179/540/2,881 on the perforated grid. All pairwise comparisons share trees and these counts are descriptive. The difference of medians, 19 versus 15 in each mask, survives arbitrary rearrangement of replicate indices. Rejecting the prespecified directional prediction in these data is warranted.

## Remaining limitation

Low, optional. The count of lower/tied/higher *matching-index* trials depends on arbitrary pairing of two independent streams. The paper describes this correctly. A future enhancement could include both histograms or the cross-family probability from the Cartesian product when users compare sampled laws. The stored p95 distributions already permit that calculation. The fixed corner root and obstacle mask limit generalization. No population confidence interval or claim of universal superiority follows.

## Reproduction evidence

The review used a clean git archive from the author-independent review snapshot and CPython 3.12.14 (Clang 22.1.3), Linux x86_64. The steps below give the executed archive, project and independent-check commands. The last two commands each exited 0. [Full verifier output](verify.txt) · [Independent check source](independent.py) · [Raw independent observations](independent.txt)

```sh
cd /workspace/20261201-3b56c536
mkdir -p /tmp/research_literature-927b8b
git archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/research_literature-927b8b
git log --format='%h %s' 927b8bdf95d70cd4c172d465c138821d4e919fa3 -- projects/*p04 _lab/batches/20261201-3b56c536/briefs/P04.json
cd /tmp/research_literature-927b8b/projects/tree-route-stretch--3b56c536--p04
python3 -B verify.py > /workspace/scratch/reviews/P04/research_literature/verify.txt 2>&1
python3 -B /workspace/scratch/reviews/P04/research_literature/independent.py > /workspace/scratch/reviews/P04/research_literature/independent.txt
```
