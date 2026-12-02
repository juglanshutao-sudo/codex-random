# V0 hand calculation

Three students seek two seats. Ranks here run from best to worst.

| Student | Acceptable schools |
|---|---|
| Ada | North, South |
| Bao | North, South |
| Cleo | South |

North's priority is Ada, Bao, Cleo. South's priority is Bao, Cleo, Ada. Each has capacity one. In Boston's first round Ada receives North and Cleo receives South. Bao exhausts both schools. Bao and South form a blocking pair because Bao prefers South to the outside option and outranks Cleo. If Bao alone reverses their two listed choices, Bao takes South in round one. Their assignment improves from outside rank three to truthful rank two.

Under DA, North holds Ada, and South initially holds Cleo. North rejects Bao, whose subsequent proposal displaces Cleo at South. Bao gets the same South seat after reversing their list. Cleo's list has length one, so that student belongs in the unmatched and first-choice denominators but has no adjacent report to test.

A limited pre-claim feasibility calculation used the Cartesian product of the three students' options including unmatched, filtered out overfilled seatings, and directly compared earlier-ranked schools with incumbents. It found exactly one stable seating (Ada at North, Bao at South, Cleo unmatched). For the predicted Boston outcome it found exactly the Bao–South block. The end-to-end tests replay this calculation through the implementation.
