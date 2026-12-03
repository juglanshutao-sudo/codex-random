# P02 independent evidence review · V1

2026-12-02 UTC · Reviewer A `/root/review_a` · independent review of problem, hypotheses, prior work and scope. Snapshot `7695ce8a74004e1910cb1d84980c95a15f490c79`. Files were read by listing the commit's project subtree and extracting each blob by object ID with `git cat-file blob`. Tests and new outputs ran in /tmp. This is a V1 review.

## Verdict

Pass for the preregistered comparison of these four particular layouts and the separate five-point threshold at each scale. The wording about parity in the title needs the adjacent qualification about length dispersion. A feasible control can narrow that ambiguity.

## Evidence

PREREGISTRATION.md defines the ring as the sampling unit, the three master seeds, 400 repeats each, the exact threshold adjudication and the finite-sample normal intervals. It appears with V0 in 17d77edd before V1 ffde4e60. I checked the two denominators, no feedback from simulated means to sample size, and the capacity bound. `python -B dimer.py study --out /tmp/f3-a-dimer-v1` followed by `diff -qr /tmp/f3-a-dimer-v1 examples/registered` exited 0. All 4,800 raw replicates and the report reproduced. Exact differences were 25/3 and 20/27 percentage points. The m4 mixed group has exactly zero dispersion in simulated occupancy, which agrees with its path geometry. The m6 threshold fails, as the paper states.

Redner's lecture treats one-dimensional irreversible dimer adsorption, and attributes the infinite-lattice limit to Flory. Lee specifically studies disordered initial conditions, while Privman and Yan change the geometry by allowing imprecisely located sites. Those papers provide context rather than evidence for these two finite contrasts. Referencing Flory directly would improve provenance. [Redner lecture](https://boulderschool.yale.edu/sites/default/files/files/boulder-lectures-sr_02.pdf) · [Flory](https://doi.org/10.1021/ja01875a053) · [Lee](https://doi.org/10.1103/PhysRevE.55.3731) · [Privman and Yan](https://pubmed.ncbi.nlm.nih.gov/27369530/)

## Independent control

Independently enumerated all permutations of edges on each finite path of length 2 through 8 with itertools.permutations. For each, greedily mark both ends of an edge if untouched, total final occupancies, then divide by (length−1)!. This uses no project functions. The registered uniform-minus-mixed differences were exactly 25/3 and 20/27 pp. A stronger control uses eight all-even gaps consisting of one m−2, six m and one m+2. This has the same number of barriers and free sites, mean m and population variance one as the all-odd 4×(m−1),4×(m+1) design. Direct enumeration gave control-minus-odd differences 55/6 and 185/189 pp. The higher moments still differ. Publish these as an explicitly exploratory control if strengthening interpretation. Do not alter the registered comparison. The reviewed results alone cannot attribute the effect magnitude uniquely to parity.
