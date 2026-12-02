# Stage record · 2026-12-01

## V0 · price and multiplicity spike

The charter proposed deterministic counting of distinct optimal SOPs, including ties created by DC choices. The first executable enumerated all nine positional patterns on a two-input bridge, enumerated every nonempty subset of eligible cubes and varied one literal price. Run `python3 -B evidence/spike.py`. It found the two unit-cost winners and a single winner after repricing, both times costing 2. See [actual stdout](../evidence/spike.txt). The spike only exercised one truth table and did not export a proof.

## V1 · portable, independently replayed optimum

Implemented complete prime generation, the ordered subset recurrence with cost/count, root witnesses, human-readable prime and truth tables, source-bound JSON certificate, standalone verifier and candidate-equivalence action. Extended the tests from one two-input table to all 81 partial two-input tables under two weight systems, all 256 complete three-input tables, 72 seeded weighted four-input cases, a published example and ten alterations of valid proofs. A separate forward-union oracle counts subsets over every legal cube. CLI acceptance uses temporary files and checks exit statuses.

Run `python3 -B verify.py`. The [acceptance log](../evidence/acceptance.txt) records successful completion in CPython 3.12.14. The saved SymPy case independently checks 16 assignments, finds the published SOP and an additional true optimum, and exhibits differences on all three DC rows. The bridge and SymPy proofs are regenerated and compared in acceptance. There has been no user study. Scope remains one output, positive integer costs, four input variables and two printed witnesses. Independent V2 findings and any subsequent improvements belong to later review stages.

## V2 · preserve the input during certificate export

Independent reviewer alpha used two directory entries for the same input file and observed that V1 replaced the input with its certificate. The batch integration agent reproduced the incorrect success exit in a private temporary-directory regression. The CLI now checks the underlying file identity and writes a complete temporary certificate in the destination directory before replacing its directory entry. The regression also verifies that another hard link to a replaced, unrelated output keeps its previous contents. The normal solve/check entry points and the full exact-minimization acceptance suite passed with Python 3.12.14. [Review and reproducer](reviews/P12-alpha.md)

## V3 · participation across all optimal covers · 2026-12-02

The SymPy example and McCluskey's chart motivated a question the V1 witnesses could not answer: if both printed optima share a term, do *all* optima share it? The `profile` command verifies the proof then counts optimal prefixes and completions through each prime's take edges. The output lists per-prime frequencies and exclusive ON rows. A prime may occur in every optimum because it uniquely covers a row or because alternatives cost more. This implementation adds no certificate fields. Both original saved certificates replay through the new command.

In the original [four-cover fixture](../examples/four-covers.json), two of the four optima use `00-1`, although both printed witnesses contain it. Only `-111` covers row 15. Prime `0-1-` is present in every optimum through cost preference. The complete seven-prime result is captured in [the profile](../evidence/four-covers-profile.txt). Reproduce with `python3 -B cover_clause.py profile examples/four-covers.json evidence/four-covers.proof.json`.

`python3 -B verify.py` checks per-prime counts and exclusive rows against independently enumerated concrete winning subsets for every partial two-input function under two price schedules, every complete three-input function and the four-cover fixture. It compares freshly solved, archived and reordered proof paths; a corrupted count is rejected on the profile CLI. Both V2 hard-link cases passed again with real files and byte-preservation assertions. [V3 acceptance log](../evidence/acceptance-v3.txt)

The independent V2 reviewer script was also rerun against this version with `python3 -B docs/reviews/P12-alpha/cover_audit.py .`. Its tests cover optimum cost and multiplicity for 6,561 three-input partial tables and 256 four-input cases, 33 rejected certificates and maximum-weight parity. This is an author-run replay of the reviewer's code. The new per-prime oracle covers all two-input specifications and all complete three-input specifications. Four-input participation is sampled by the worked fixture. [Replay log](../evidence/v2-audit-replay.txt)
