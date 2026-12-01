# Iteration ledger

| Stage | Change and goal | Repeatable evidence |
|---|---|---|
| V0 | Implement the snapshot and buffered-write mechanism. Check the risky distinction between rerunning the program and replaying its buffered writes. Then change one target to collide with the first writer. | `python3 spike.py`; [captured output](evidence/v0.txt) includes both serial alternatives and the conflicting cell's committed writer/version. |
| V1 | Complete the learner workflow with a validated JSON language, explicit schedule and abort, committed versions, text and JSON reports, all committed-program serial projections, independent expectations and three runnable cases. | `python3 -m unittest -v`; [test log](evidence/v1-tests.txt). Run `python3 replay.py examples/on-call.json` or add `--json` and compare the corresponding captured output. |

The comparison metric checks final cells and the local observations of committed programs. The on-call case has 0/2 matching serial orders. The contested example has 1/1 and the visibility example has 1/2. These figures concern the three specified schedules. V1 is the baseline for independent review.
