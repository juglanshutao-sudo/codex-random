# Iterations

## V0 · end separation experiment

The first risk was whether a part-count adjustment can replace an actual sequence of cuts. The [probe](../studies/end_probe.py), SHA-256 `2bb991d935ed`, replayed 3,080 board/kerf/part combinations. Charging a blade pass on every part wrongly rejected 138 placements. Charging only between parts wrongly accepted 110 placements. The two-case predicate (exact end or full final separation) had zero mismatches. This justified the endpoint rule for V1. V0 did not assign finite boards. Run `python studies/end_probe.py`. [Raw output](../evidence/v0-end-probe.json)

## V1 · finite inventory and material verification

Added named inventory, end trims with physical blade passes, a greedy incumbent, budgeted bounded pattern search, a coordinate certificate and a separately reconstructed material audit. The saved frame order drew 3,593 mm and used 76 search units. The serialized export was reopened through the CLI verifier and printed as a bench sheet. Seven tests passed, including 220 seeded checks against all labeled assignments on tiny orders, zero-budget outcomes and modified certificates. The exact enumerator is exponential, so larger jobs may produce only a feasible result. The verifier reproduces the same search for objective claims and uses a separate coordinate check for material validity. The independent exhaustive oracle is limited to tiny test jobs. [Tests](../evidence/v1-tests.txt) · [Artifact hashes](../evidence/v1.sha256)

## V2 · interchangeable stock

The external reviewer found that the 100,000-visit default could not certify ten boards even though each board had exactly one usable slot. V2 canonicalized the used prefix of boards with equal raw and usable length and kept individual stock IDs and cut origins. The reviewer’s example reached the same incumbent in 41 visits and proved the minimum. The mixed exact-fill fixture dropped from 65,029 visits to 5,561. Nine tests passed. The frame order had no interchangeable boards and still used 76 visits. Certificates acquired a search-format version so archived V1 proofs could replay. V2 still lacked a per-size bound. [Independent report](../reviews/p07-v1.md) · [V2 snapshot hashes](../evidence/v2.sha256) · [V2 measurements](../evidence/v2/work.json)

## V3 · finite per-size coverage

Added a suffix 0/1 capacity table for each exact length, respecting positive end slivers, physical board supply and raw draw cost. Search can now prove the reviewer’s equal-stock case, the mixed-cost same-capacity case and the 13-for-12 shortage in one visited state apiece after preprocessing. Mixed-size exact fill takes 2,657 visits. Fourteen tests passed, including 620 independently enumerated tiny jobs and archived V1/V2 certificate replay. The exported frame sheet still balances 3,593 ticks and its new search proof takes 71 visits. Larger mixed-size requests can exhaust the work budget because the relaxation lets size classes share the same capacity. No field productivity or wall-clock speedup claim is made. [Comparison and bound derivation](search-study.md) · [Final tests](../evidence/v3/tests.txt) · [Release digest](../evidence/v3.sha256)
