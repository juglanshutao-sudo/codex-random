# Clause Court · independent certificate review

Reviewer /root/systems, V1 db1332ab, 2026-12-01 UTC, Python 3.12.14. Reviewed court.py, dimacs.py, solver.py and checker.py in the supplied source and executed the pinned git archive. Owner /root/p13.

## Adversarial classroom exercise and result

Constructed a six-variable cube where for each of 64 Boolean corners there is one six-literal clause false only on that corner. Declared one unused seventh variable and appended a tautology and a duplicate of source clause 1. Independently enumerating all corners proves that removing one of the 64 distinct conditions opens exactly that corner. This stresses both branching and persistent source-occurrence IDs.

Ran court.py solve to a JSON file, copied it under a new name, removed the first file, and verified the copy. Output was “Verified UNSAT: 64 core clauses, 64 deletion witnesses, 64 assignments exhausted.” Verified the SHA-256 from raw bytes, that the reported core was exactly IDs 2..64 and 66, that no corner satisfies the core and that each returned witness falsifies just its matching core occurrence. Flipping one bit in the first witness caused exit 2 with “deletion witness for 2 disagrees with clause 2.” Removing original clause 14 opened a previously blocked corner. solve and verify returned SAT with [false,false,true,true,false,true,false], which independently satisfies all 65 clauses, with unused variable false. A comment-only source change invalidated the old certificate. A 15-variable source returned 2 with the 14-variable profile limit. The bundled ten unittest methods passed.

Repeat with python -B P13-systems-check.py /path/to/checkout-parent; the sibling review script uses only stdlib and creates its own fixtures. The public commands are python -B court.py solve FORMULA -o CERT and python -B court.py verify FORMULA CERT.

## Contradictory metadata accepted

Added core=[1] and witnesses=[] to the already-valid examples/repair.json SAT certificate. Verify returned 0 with “Verified SAT: model satisfies all 4 clauses.” Added model=[true,true,true,true] to examples/chain.json UNSAT. Verify again returned 0 with the original UNSAT success. The SAT/UNSAT conclusions are mathematically correct for the fields actually inspected. The enlarged artifacts assert mutually incompatible status-specific fields, so a downstream reader can interpret unverified data as part of the checked certificate. checker.py tests neither opposite-variant fields nor the allowed key set. Recommend rejecting reserved fields from the opposite certificate variant and documenting extensions, with two file-level regression tests. No defect in the extraction, proof semantics or reference results was observed. Suitable after artifact-schema tightening; real student comprehension remains untested.
