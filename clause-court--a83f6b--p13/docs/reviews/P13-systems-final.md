# Clause Court — independent final review

**Accepted at f0cdb27304aeae7cfe934da8e1bcbde49000121d.** Reviewer /root/systems, 2026-12-02 UTC, Python 3.12.14. Ran a fresh git archive of the pinned commit and inspected the variant-specific certificate checker, the enumeration order, result budget handling, completeness flag and staging of new bundles. Original defect reviewed at db1332ab.

## Regression

The SAT file with added core and witnesses and the UNSAT file with added model, both previously accepted, now each exit 2 and identify the unexpected fields. In the same public run a fresh six-variable cube retained all 64 required occurrences and 64 independently verified deletion witnesses. Dropping one of the distinct clauses produced the single independently predicted six-bit corner and false for the unused seventh variable. Corrupting a witness or changing the original formula bytes still rejected the old certificate. Fifteen bundled unit tests passed.

## Alternative cores and budget boundaries

Constructed ten source occurrences over four variables: (x), (x), (¬x∨y), (¬y), (¬x∨z), (¬z), (w), (¬w), the empty clause, and a tautology (y∨¬y). Independently tried all 16 assignments on all 1,024 clause subsets, tested whether each unsatisfiable subset became satisfiable after each single deletion and obtained exactly six minimal cores. Their occurrence IDs are {9}, {7,8}, {1,3,4}, {1,5,6}, {2,3,4} and {2,5,6}.

Ran the public alternatives command into three fresh directories. At a result cap of exactly six and subset budget 1,024, the tool correctly distinguished an exactly full result list from truncation, returned all six and marked the manifest complete after 1,024 candidates. At result cap five, it returned five valid cores and marked the result partial after observing another core at candidate 106. With subset budget one, it emitted zero cores with an explicit partial/subset-budget status. Every JSON certificate in the six- and five-core bundles passed a separate CLI verify invocation. Independent truth evaluations checked every recorded model against its remaining clauses and the dropped clause. Changing a deletion ID in a reloaded certificate yielded exit 2, “unexpected or repeated deletion witness ID.”

Reproduction: python -B P13-systems-check.py PARENT exercises the V1 failure cases. python -B P13-systems-final-check.py PROJECT regenerates all independent truths and runs the actual file workflows. These examples validate classroom-sized formulas within the stated limits; they supply no evidence of student comprehension or industrial-scale performance.
