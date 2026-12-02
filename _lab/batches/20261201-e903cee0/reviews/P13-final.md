# Version Cairn · independent final retest

Reviewer /root/p02, uninvolved in P13 implementation and author of the original V1 review. On CPython 3.12.14/Linux I copied all 28 project files at commit 48e76c2c to a private directory and matched each Git blob hash. I inspected the forced-propagation search and deduction checker, then ran the tests, benchmark and held-out CLI workflows.

**Forced-chain cost.** `python3 -m unittest discover -s tests -q` passed 13 tests. `python3 experiments/chain_scale.py --version reviewed` timed five solves per size after warmup and verified every selected version. Median times for 1k/2k/4k/8k packages were 0.00227/0.00468/0.00894/0.01856 s. My original build took 0.2346 s at 4k, versus 0.00894 s here under the same workspace conditions. Scaling in this family is consistent with the singleton-propagation change. Branching catalogs can still need exponential search.

**Transitive diagnosis.** Recreated my held-out step0…step20 catalog. A second root forces step20=b, while step19 forces step20=a. The CLI resolve/verify/explain exit codes were 1/0/0. Its minimal core [0,1] had 21 forced deductions. Explanation identified the terminal component, named every chain component and named both incompatible source releases and required labels. The verifier checked the saved proof.

**Real branching and tampering.** I generated A→B→C→A, each with labels 0 and 1, with each selected release requiring the opposite label at the next component. Both A alternatives imply a contradiction and neither is forced initially. With root A unrestricted, the CLI returned core [0], the search fallback and an accurate explanation of its limits. Allowing C=1 to point to A=1 produced the verified lock A=1, B=0, C=1. The verifier rejected (i) a forged lock setting C=0, (ii) one with an unreachable extra package, and (iii) the old unsatisfiability certificate rebound to the now-satisfiable catalog digest.

**Disposition.** Both original findings close for their stated inputs. The final behavior supports reproducible offline resolution, checked forced-path explanations and explicit search verification when a deduction requires genuine branching.
