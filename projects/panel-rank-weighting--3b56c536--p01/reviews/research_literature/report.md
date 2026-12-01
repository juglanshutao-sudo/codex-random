# P01 independent problem and literature review

Project ID `20261201-3b56c536-P01`. Reviewer `/root/research_literature`. Frozen commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`. Scope covers the V1 implementation, registered brief, results and comparison materials.

**Verdict. PASS for the registered finite-panel experiment. No open blocking findings.**

## Question and prior work

Changing the unit of evidence makes sense when an assessor group shares information. Conitzer et al.’s likelihood analysis makes conditional independence given the true order an explicit modeling choice. This creates a substantive reason to test the dependence intervention. The proposed reciprocal-group-size weight is a sensitivity analysis. The present noise model provides no likelihood-optimality guarantee for it. The project stays within that scope. [Conitzer, Rognlie and Xia, IJCAI 2009](https://ijcai.org/proceedings/2009/29)

Preferential Voting Tools publishes a six-vote tie with minimum distance 7 and two optimal orders, both headed by possible winners. Corankco accepts both a per-ranking weight and a repetition count. ConsRank already implements exact and heuristic median searches and accepts ties. The study’s contribution is the paired comparison and forced-head diagnostics under a specified dependence process. Its references support this limited comparison. [Preferential Voting Tools](https://pref-voting.readthedocs.io/en/stable/other_methods.html) · [Corankco](https://corankco.readthedocs.io/en/latest/corankco.html) · [ConsRank](https://cran.r-project.org/web/packages/ConsRank/refman/ConsRank.html)

## Design and independent result

The question, tie-credit endpoint, rejection rule, controls and sample-size floor appear in the ancestor brief. A second ancestor 8a1e052 freezes the exact seeds, group sizes, proposals and counterexample-selection rule before the results. The two methods receive identical observations. Holding 16 ballots fixed across both size designs and using the same marginal swap kernel makes the change of group dependence interpretable. Equal-size invariance follows from a scalar multiple of the objective.

My oracle represents each strict order by the directions of its ten candidate pairs. For every one of the 480 held-out profiles I independently scored all 120 permutations twice, recovered every first-choice winner, calculated the tie credit and selected the lexicographic witness. The experiment’s public simulation function supplied ballots. I did not use its solver. Every winner set, witness, and credit matched the trial CSV. The released scores of +0.1833 under shared prototypes and −0.2125 under independent prototypes have the signs specified in the README. The permissive rule “greater than zero” is a descriptive cutoff, with paired seed SE reported.

## Remaining limitation

Low, optional. The reported witness distances are descriptive of the chosen lexical witness. In the 13,1,1,1 shared cell, 63 of 120 group-weighted profiles had equally optimal rankings with different distances from truth. Across these seeds, even the mean worst-case group distance, 1.8583, was below the mean best-case ballot distance, 2.3417. The reverse separation held under independence. If whole-order performance is discussed in a new revision, publishing those bounds would make that secondary claim invariant to candidate naming. No field data establish that actual group labels capture dependence. The artificial ranks establish a finite controlled effect.

## Reproduction evidence

The review used a clean git archive from the author-independent review snapshot and CPython 3.12.14 (Clang 22.1.3), Linux x86_64. The steps below give the executed archive, project and independent-check commands. The last two commands each exited 0. [Full verifier output](verify.txt) · [Independent check source](independent.py) · [Raw independent observations](independent.txt)

```sh
cd /workspace/20261201-3b56c536
mkdir -p /tmp/research_literature-927b8b
git archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/research_literature-927b8b
git log --format='%h %s' 927b8bdf95d70cd4c172d465c138821d4e919fa3 -- projects/*p01 _lab/batches/20261201-3b56c536/briefs/P01.json
cd /tmp/research_literature-927b8b/projects/panel-rank-weighting--3b56c536--p01
python3 -B verify.py > /workspace/scratch/reviews/P01/research_literature/verify.txt 2>&1
python3 -B /workspace/scratch/reviews/P01/research_literature/independent.py > /workspace/scratch/reviews/P01/research_literature/independent.txt
```
