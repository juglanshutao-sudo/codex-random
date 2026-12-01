# Development record

## V0 · Feasibility of an independent oracle

Owner `/root/p09` evaluated the dual construction before writing the bitset enumerator. A 3×3 context with a universal attribute and two disjoint properties should be a diamond. `python3 oracle.py` enumerated object subsets, kept their distinct row intersections, recovered the four extents and found all four covers by strict three-set comparison. The full attribute set has empty extent and the top intent contains the universal attribute. These cases establish the required empty-intersection convention. [Captured output](evidence/v0.txt)

## V1 · End-to-end binary context and implication CLI

Owner `/root/p09` implemented CSV ingestion, bitset derivations, prefix-tested NextClosure, one-attribute cover candidates, JSON export and complete row-level implication witnesses. Added explicit indication of a zero-support premise. CPython 3.12.14 replay of the commands in the README exercised public entry points for a false, supported true, and vacuous true implication. The 12-object input gave 10 concepts and 15 covers. The independent object-subset oracle tested all 4,096 subsets. Four unittest methods passed including all 689 contexts of dimensions 0…3 per side, 64 ordered implication pairs, malformed CSV, Unicode, and limits. The documented three-object context of the concepts project returned its published five concepts and its King Arthur query. [Full output](evidence/lattice.json) · [Independent check](evidence/verify.json) · [Query](evidence/counterexamples.json)

The oracle's exponential search limits verification to small tables. The enumeration cap guards the number of concepts; very wide contexts still allow many attempted closures per successor. Independent review and any resulting revisions are pending.
