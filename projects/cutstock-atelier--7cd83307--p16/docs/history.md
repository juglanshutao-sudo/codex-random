# Iterations

## V0 · end separation experiment

The first risk was whether a part-count adjustment can replace an actual sequence of cuts. The [probe](../studies/end_probe.py), SHA-256 `2bb991d935ed`, replayed 3,080 board/kerf/part combinations. Charging a blade pass on every part wrongly rejected 138 placements. Charging only between parts wrongly accepted 110 placements. The two-case predicate (exact end or full final separation) had zero mismatches. This justified the endpoint rule for V1. V0 did not assign finite boards. Run `python studies/end_probe.py`. [Raw output](../evidence/v0-end-probe.json)

## V1 · finite inventory and material verification

Added named inventory, end trims with physical blade passes, a greedy incumbent, budgeted bounded pattern search, a coordinate certificate and a separately reconstructed material audit. The saved frame order drew 3,593 mm and used 76 search units. The serialized export was reopened through the CLI verifier and printed as a bench sheet. Seven tests passed, including 220 seeded checks against all labeled assignments on tiny orders, zero-budget outcomes and modified certificates. The exact enumerator is exponential, so larger jobs may produce only a feasible result. The verifier reproduces the same search for objective claims and uses a separate coordinate check for material validity. The independent exhaustive oracle is limited to tiny test jobs. [Tests](../evidence/v1-tests.txt) · [Artifact hashes](../evidence/v1.sha256)
