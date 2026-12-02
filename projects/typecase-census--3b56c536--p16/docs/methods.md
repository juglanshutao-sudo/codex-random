# Methods and reproduction

## Extraction and attribution

A candidate's SHA-256 covers the exact sfnt byte string parsed by fontTools. The parser asks for platform and encoding pairs in this order, stopping at the first present pair.

```
(3,10) (0,6) (0,4) (3,1) (0,3) (0,2) (0,1) (0,0)
```

These are the default fontTools preferred pairs. For each pair, the first matching subtable in file order wins. Format 14 and symbol/legacy tables are outside this policy. Supported chosen subtable formats are 0, 2, 4, 6, 12 and 13. An unsupported chosen subtable raises a parse error. A face lacking a preferred Unicode subtable contributes zero coverage and gets a null subtable record. Each requested point with a mapping to glyph ID greater than zero is retained. Glyph IDs must lie within the font's glyph count.

The reachable union is the intersection of the supplied repertoire with positive mappings from any candidate. Reachable points determine the optimization target. Only the complement appears in the unresolved list. The selected IDs are sorted. For overlapping mappings, the first selected ID owns the attribution. A private scalar of a selected face appears in that face alone among the selection. The witness chooses the smallest such scalar and gives the glyph ID across every selected face, using 0 for no positive mapping. Private scalars certify irredundancy of this selection.

## Exact search and bounds

Represent each requested scalar as one bit. Greedily take the largest currently uncovered gain, breaking ties on ID. Scan those choices in reverse, deleting any whose peers still cover the entire target. This produces a feasible, irredundant incumbent. Deleting one redundant face cannot make another previously essential face redundant.

If the reachable union is empty, the unique solution is the empty tuple. Otherwise, start the exact search at the ceiling of target size divided by the maximum size of one face's reachable set. Visit each candidate cardinality up to incumbent size. For each cardinality enumerate tuples in increasing index order. Skip candidates with zero marginal gain, insufficient remaining slots/faces, impossible suffix union, or residual count exceeding the remaining slots times maximum marginal gain. These prunings cannot exclude a minimum cover. Every member of a minimum cover has a private scalar, hence a positive marginal gain in every ordering of that cover.

The first complete solution is the minimum count and the first lexicographic tuple of that size. Search node counts include pruned and terminal calls. A node-budget interruption returns the incumbent and current cardinality as a valid lower bound. Equal bounds establish cardinality, even if the lexicographic tie is unsettled. The status stays incomplete in that case. No timing assumption enters the budget.

The separate verifier recomputes all candidate hashes and replays extraction and search. It then uses fontTools' own preferred-cmap API to reread selected files and check private memberships and union. On at most 12 candidates it evaluates combinations by increasing size using Python sets and no solver pruning. For an incomplete report, that independent oracle can identify a better tuple. The saved optimization status always describes the original bounded run.

## Executed comparisons

The fixture generator builds seven sfnt files with real cmap, glyph, metric and naming tables. Its timestamp is fixed. Rebuild with `python3 -B make_fixtures.py`. The raw format 12 table contains an explicit U+0058 → gid 0 group. The test decodes that group from sfnt bytes and also checks that space's mapped glyph has no contours.

Run `python3 -B probe_v0.py` for the initial TTF experiment. Run `python3 -B experiment.py` for the CSV. Seed 42137 drives 128 independent eight-face instances, each mask drawn from 10 bits. Each row gives all candidate masks, unpruned greedy-first order, exhaustive optimum, bounded and full search results. IDs index masks from zero. Both selection methods receive identical candidates and identical reachable unions. Greedy exceeds the optimum in 12/128 trials. At three nodes the solver reports incomplete in 123/128 trials. Trial 10 leaves a three-face incumbent and lower bound two. Exhaustive search finds faces 2 and 4 cover all ten scalars. These observations concern this seed and synthetic distribution.

`python3 -B verify.py` replays the saved JSON and CSV, regenerates fixtures in a temporary directory, checks all 512 triples of three-bit faces against an independent exhaustive implementation, checks bounds under four small budgets, and tests the normal CLI, signatures, mutations, formats and rejection paths. It constructs real font files for the trial 10 interruption. [Raw trials](../evidence/trials.csv) · [V1 execution](../evidence/verification-v1.txt)
