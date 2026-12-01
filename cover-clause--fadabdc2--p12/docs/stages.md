# Stage record · 2026-12-01

## V0 · price and multiplicity spike

The charter proposed deterministic counting of distinct optimal SOPs, including ties created by DC choices. The first executable enumerated all nine positional patterns on a two-input bridge, enumerated every nonempty subset of eligible cubes and varied one literal price. Run `python3 -B evidence/spike.py`. It found the two unit-cost winners and a single winner after repricing, both times costing 2. See [actual stdout](../evidence/spike.txt). The spike only exercised one truth table and did not export a proof.

## V1 · portable, independently replayed optimum

Implemented complete prime generation, the ordered subset recurrence with cost/count, root witnesses, human-readable prime and truth tables, source-bound JSON certificate, standalone verifier and candidate-equivalence action. Extended the tests from one two-input table to all 81 partial two-input tables under two weight systems, all 256 complete three-input tables, 72 seeded weighted four-input cases, a published example and ten alterations of valid proofs. A separate forward-union oracle counts subsets over every legal cube. CLI acceptance uses temporary files and checks exit statuses.

Run `python3 -B verify.py`. The [acceptance log](../evidence/acceptance.txt) records successful completion in CPython 3.12.14. The saved SymPy case independently checks 16 assignments, finds the published SOP and an additional true optimum, and exhibits differences on all three DC rows. The bridge and SymPy proofs are regenerated and compared in acceptance. There has been no user study. Scope remains one output, positive integer costs, four input variables and two printed witnesses. Independent V2 findings and any subsequent improvements belong to later review stages.
