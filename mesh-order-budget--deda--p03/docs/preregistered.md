# P03 • Reordering budget on sparse mesh operators

Batch 20261201-deda2bae. Question: when does graph ordering recover the geometry hidden by a random numbering, and when do those gains pay for reordering a CSR matrix used repeatedly? Target reader: a numerical developer choosing whether to preprocess a repeated matrix-vector product.

## Prior work read on 2026-12-01

- SciPy's reverse_cuthill_mckee documentation, lines 30–54. The permutation applies to both axes. The default combines A and its transpose. We use a diagonal-free, structurally symmetric adjacency and symmetric_mode=True. https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.csgraph.reverse_cuthill_mckee.html
- NetworkX RCM implementation, lines 75–76, 138–158 and 161–175. Traversal treats each connected component separately, sorting the current vertex's unseen neighbors by degree. Sorting *all* vertices by degree therefore makes a mechanistically different control. https://networkx.org/documentation/stable/_modules/networkx/utils/rcm.html
- Boost Graph Library 1.85, Cuthill-McKee ordering, lines 48–62. Starting vertices influence quality. The emitted list maps a new index to an old vertex. We pin the library version in results, canonicalize CSR and compare SpMV after applying the same permutation to x and y. https://www.boost.org/doc/libs/1_85_0/libs/graph/doc/cuthill_mckee_ordering.html

## Registered design

Mechanism: degree-ordered breadth-first layers constrain distances between adjacent coordinates on low-dimensional meshes. Matrix: shifted graph Laplacian I+D−A, double-precision CSR. Compare identity, stable global degree order (ties retain input order), SciPy RCM. Fixed seeds 11, 23, 37, 53, 71; paired natural and shuffled input labels on square meshes (32², 96²), elongated meshes (8×128, 16×576), cubes (10³, 21³). Auxiliary path and center-numbered star (17 and 257 vertices) expose failures. A separate 512² shuffled square probes working sets beyond small cache. Physical graph held fixed across permutations.

H1: in each of six shuffled mesh family/size cells, median RCM half-bandwidth and lower profile ≤50% of each baseline over seeds. Any cell missing either bound falsifies the aggregate claim. H2: on centered stars, RCM worsens half-bandwidth while improving profile. Report all negative cells. Exploratory performance: report speedup only for paired timing differences consistently positive across rounds; if mixed, report uncertainty. No threshold based on structural metrics implies a time benefit.

B=max edge distance; profile=sum over i of i−min({i} union neighbors(i)). Check exact path values B=1, profile=n−1, half-bandwidth invariance under sequence reversal, and (A[p,p] x[p])=(Ax)[p] within 1e−11. Test disconnected components and isolates. Measure single-thread warm CSR SpMV, setup (ordering + CSR slicing/canonicalization + vector permute), identical timed kernels, randomized method order and repeated blocks. Record all timings and versions, per-cell medians, and break-even ceil(setup/saving) only with positive per-call saving. Assume vectors persist in permuted coordinates. No conclusions about factorization or distributed workloads.

## Bounded feasibility check

SciPy 1.17.0, 17 vertices. Natural path gives (B, profile)=(1,16) for both input and RCM. Centered star gives (8,44) naturally and (15,16) under RCM. This confirms that the lower profile can improve as bandwidth nearly doubles. Only these two toy inputs were run before registration.

## Independent alternative

Pairwise vs sequential summation of signed, near-canceling measurements. Change the reduction tree, compare absolute error to math.fsum across log-uniform dynamic ranges and cancellation constructions; record runtime and adversarial cases. Distinct mechanism (floating-point accumulation), data and metric.
