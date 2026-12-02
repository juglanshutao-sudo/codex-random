# Tree Route Stretch

A one-hop shortcut on the perforated grid became a 47-hop walk in one sampled spanning tree. This offline experiment lets graph researchers compare how two ways of choosing a routing backbone affect the same journeys. Choose a grid, place obstacles, specify a root and terminal pairs, and replay the detours edge by edge.

![Empirical distributions of replicate edge-stretch tails and longest witnessed paths on both 10 by 10 lattices](evidence/results.png)

## Result

The registered prediction was that uniform spanning trees would reduce the median replicate 95th-percentile stretch for adjacent pairs on the corner-rooted open square. **The experiment rejects that prediction for the tested open 10 × 10 grid.** The fixed obstacle mask gave the same direction. Each number below summarizes 60 trees per family. The three counts compare Wilson’s p95 with BFS’s p95 at matching replicate indices.

| Grid | Vertices / edges | Median p95, Wilson | Median p95, BFS | Wilson lower / tied / higher | Worst edge trip, Wilson / BFS |
|---|---:|---:|---:|---:|---:|
| Open | 100 / 180 | 19 | 15 | 2 / 7 / 51 | 43 / 19 hops |
| Perforated | 84 / 132 | 19 | 15 | 3 / 8 / 49 | 47 / 25 hops |

On the open grid, the two constructions retained exactly 99 of 180 direct edges each time. Of 10,800 edge trips per family, Wilson produced 1,810 three-hop trips and BFS produced 885. Wilson also placed some adjacent pairs as far as 43 hops apart. The upper tail captures this tradeoff. Six supplied terminal pairs show how to test specific journeys. The BFS root controls had stretch one for all 10,920 root trips across the two cases. Uniform trees had root stretches as high as 33 and 39. Each family produced 60 distinct trees on each mask.

In perforated-grid Wilson replicate 20, the direct edge from (3,1) to (4,1) took the 47-hop route drawn above. The coordinate list, tree seed and direct route appear in the [summary](evidence/study/summary.json). The [sampled trees](evidence/study/trials.csv) preserve their complete edge sets.

## Run it

The sampler, CLI and verifier use the Python standard library. The evidence was generated with CPython 3.12.14 on Linux. Run commands from this directory.

```sh
python3 -B study.py --out /tmp/my-tree-study
python3 -B verify.py
python3 -B study.py --help
```

Use a fresh output path for each run. Copy [the study input](examples/study.json), edit its grid, and pass it with `--config my-grid.json`. For example, this three-cell corridor has one possible spanning tree and gives both methods stretch one.

```json
{
  "seed": 9, "trials": 4,
  "cases": [{
    "name": "corridor", "width": 3, "height": 1,
    "root": [1,0], "blocked": [],
    "pairs": [[[0,0],[2,0]]]
  }]
}
```

Coordinates are zero-based [x,y], increasing rightward and downward. Each case needs a distinct name, positive grid dimensions, a free root and at least two connected cells. Blocked cells and explicit pairs are optional lists. Terminal pairs must have two distinct accessible endpoints and be unique up to reversal. The CLI reports all connected component sizes when a mask disconnects the grid.

## Design and measurement

- Each lattice has unit edges between orthogonal neighbors. The open condition uses all cells. Four 2 × 2 holes are fixed in the second condition. The root is the upper-left corner for both. Every edge, root-to-other-vertex route and supplied terminal query is set before drawing trees. A query can belong to two labeled groups. Each group has a separate analysis.
- Wilson starts with the root, considers the remaining cells in row-major order, and takes uniform simple-random-walk steps to the current tree. It keeps each vertex’s last exit. Following last exits from the start removes walk loops and attaches the surviving path. A breadth-first traversal independently shuffles each dequeued cell’s neighboring cells before recording first discoveries. The shuffles randomize tie breaking among shortest routes. Different BFS trees can have different probabilities.
- Rows numbered 0–59 align the two families on case, replicate and endpoint set. The independent random streams use the first eight bytes of SHA-256, big endian, of compact JSON `[master_seed,case_name,method,rep]`. Tree construction never reads the evaluated journeys.
- Stretch is tree hops divided by original shortest-path hops. Each replicate’s edge p95 uses sorted rank ⌈0.95 × edge count⌉, counting from one. The main statistic takes the ordinary median of those 60 replicate p95 values. Graph-distance stratification is exact. For the root and terminal groups, a ratio of three may reflect different absolute distances, so the exact numerator and denominator remain available.
- Every draw checks unique edges, edge membership, reachability, tree size, and shortest-distance controls. Extremal witnesses select the first observation achieving the largest ratio within each case, family and group. The whole-grid graph has a single connected component in both conditions.

### Output files

| File | Contents |
|---|---|
| `config.json` | Resolved study input. |
| `trials.csv` | One tree per row, including exact seed, edge mean, p95, maximum and maximum root stretch. The hexadecimal bit mask selects entries in the lexicographically sorted list of undirected edges (lesser vertex ID first). Bit zero selects the first entry. |
| `routes.csv.gz` | Every measured journey, including case, method, zero-based replicate, endpoint group, endpoint IDs, original distance and tree distance. A vertex ID equals y × width + x. |
| `summary.json` | Distinct-tree counts, p95 histograms, replicate comparisons, extreme routes and pooled tree-distance histograms for each endpoint group and exact baseline distance. Pooled observations share trees. |

A raw route file can be read with `gzip -dc evidence/study/routes.csv.gz | head`. To render the figure from another result directory, install Matplotlib 3.10.8 and run `python3 -B figure.py /tmp/my-tree-study my-results.png`. The saved [PNG](evidence/results.png) needs no plotting packages to view.

### Verification and scope

[The four-cycle probe](probe.py) explicitly erases loops as they occur. Removing any one of the four cycle edges gives all four possible spanning trees. Across seeds 0–4095, the omitted-edge counts were 1,021, 1,013, 1,078 and 984 (uniform expectation 1,024 each). [Raw counts](evidence/probe.json). This is a finite support and frequency diagnostic.

The verifier replays the full experiment byte for byte, compares the last-exit sampler against the explicit-erasure counts, and rebuilds all 240 tree masks using an independently constructed lattice. Independent breadth-first distances check all 60,720 route records, group-specific extremal paths and distance histograms. It also exercises disconnected masks, a single-tree corridor, blocked roots, invalid terminals and existing output paths. [Verifier](verify.py)

These are finite seeded comparisons on two fixed grids and six example terminal pairs. The study estimates a sample statistic. It supplies neither a universal ordering across roots and topologies nor a population confidence interval. A corridor already forces a tie between both methods. Uniform sampling targets tree probability. Low-stretch construction targets an embedding objective. On the perforated grid, average edge stretch across all draws is 3.794 for Wilson and 3.833 for BFS even though Wilson’s median p95 is higher.

## Sources and provenance

- Boost.Graph documents Wilson’s loop-erased sampler, the reachability condition and uniform probability at constant edge weight. This implementation uses an unweighted undirected grid, diagnoses disconnected masks first and preserves every sampled backbone. Boost also supports directed and weighted cases. Boost.Graph uses the Boost Software License 1.0. [Boost.Graph random_spanning_tree](https://www.boost.org/latest/libs/graph/doc/html/graph/algorithms/spanning_trees/random_spanning_tree.html)
- NetworkX 3.1 documents its Kulkarni A8 sampler, selectable seed and uniform law when the weight parameter is omitted. Here seeds identify specific trees and the four-cycle provides an exact support check. The different algorithms and random streams preclude a seed-for-seed output comparison. NetworkX uses a BSD three-clause license. [NetworkX random_spanning_tree](https://networkx.org/documentation/networkx-3.1/reference/algorithms/generated/networkx.algorithms.tree.mst.random_spanning_tree.html)
- Elkin, Emek, Spielman and Teng define edge stretch by tree distance over edge length and give a low-average-stretch construction. On these unit grid edges their per-edge definition equals our adjacent-pair ratio. Their guarantees concern their construction and an average. Our empirical endpoint is a replicate tail, with individual means also recorded. SIAM holds copyright to the 2008 paper. [Lower-Stretch Spanning Trees](https://www.cs.bgu.ac.il/~elkinm/sicomp_final.pdf)

The source code, generated synthetic records, configurations and figure are original to this project. The linked documents are attributed as references. See the [MIT license](LICENSE) and [iteration record](ITERATIONS.md).

## An exact comparison between mean and tail stretch

Run `python3 -B census.py 4 3 /tmp/new-census` to enumerate all 2,415 spanning trees of a 4×3 open grid. Each row contains its edge mask, exact mean stretch and 95th percentile. A smaller mean can come with a larger tail. In the published edge order, mask 16339 has mean 33/17 and p95 of 7, while mask 128362 has mean 35/17 and p95 of 5. The edge order in the JSON lets readers reconstruct both trees.

The 64 trees that preserve every root distance form a proper subset of all trees. Shuffling BFS neighbor order does not imply all those trees have equal probability. On a separate 3×2 ladder the independent reviewers enumerated 15 spanning trees; both sampled families had median p95 of 3. This counterexample limits the interpretation of the 10×10 comparison. [All 4×3 tree masks](evidence/census/trees.csv) · [Independent ladder experiment](reviews/research_reproduction/report.md)
