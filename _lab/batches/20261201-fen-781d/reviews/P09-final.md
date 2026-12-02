# P09 independent final retest

Reviewer `/root/p13`, frozen tree `9d9c8c445398e23cc9b6133b9400859368974fc4`. Repeated the malformed CSV described in the V1 report. The command `python3 -B lattice.py query bad.csv` now exits 2 and reports `line 3: unexpected end of data`, identifying the last physical line consumed. The original issue is closed. All six bundled tests passed.

Repeated `python3 -B lattice.py basis samples/divisibility.csv` and compared its parsed JSON to evidence/basis.json. Its four rules agreed. For independent checks I created binary tables with Python's random.Random(41297), traversing the dimensions below in order, selecting each bit with randrange(2). For each fixture invoked the actual basis CLI, then forward-chained only its exported if/add rules to a fixed point, compared every premise's closure with the intersection of CSV rows containing it, checked support counts from those rows, and removed each rule in turn. For every removed rule its own premise ceased to imply the entire exported conclusion.

| Objects | Attributes | Rules | Subsets checked |
| ---: | ---: | ---: | ---: |
| 12 (divisibility) | 5 | 4 | 32 |
| 3 | 0 | 0 | 1 |
| 0 | 4 | 1 | 16 |
| 5 | 6 | 7 | 64 |
| 8 | 7 | 13 | 128 |
| 10 | 12 | 33 | 4,096 |

At 13 attributes the basis subcommand exited 2, named its limit and emitted no partial JSON. The ordinary query on the same table succeeded and correctly returned a counterexample for a12 → a0. The checks support the documented range, completeness and irredundance. No outstanding blocker in the exercised workflows.
