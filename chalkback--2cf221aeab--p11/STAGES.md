# Execution record

| Stage | Goal | Change and executed check | Remaining |
|---|---|---|---|
| V0 | Undo all VM state exactly | Implemented bounded instruction deltas and atomic step. Ran a nine-instruction variable overwrite/print/halt, compared every reverse state with preserved full snapshots. [Raw result](evidence/v0.json). | Control flow, teaching interaction, portability. |
| V1 | Reproduce a classroom diagnosis end to end | Added label compiler, signed integer semantics, debugger, digest-linked trace export and independent replay, scripted lesson and error handling. Ran [verify.sh](verify.sh), including 80 generated arithmetic programs and every reverse prefix. Correctly exposed the first wrong write and reproduced all 61 executed steps from the exported file. [Test log](evidence/v1.log). | Independent critique; measure memory/trace cost and harden uncovered cases. |
