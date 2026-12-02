# Build record

## V0 · Can partner identity change the outcome?

Before implementing a state graph, the suffix-consuming experiment enumerated every legal schedule of three manually specified processes. Predicted results were a one-event stall if the display consumes the first job and a three-event finish if the worker consumes it. From the project directory run `python evidence/v0.py` and compare with [the captured output](../evidence/v0.txt). Both predictions held. The prototype enumerates histories repeatedly and lacks input parsing, state merging, limits and certificate validation.

## V1 · Analyze, export and replay

Added a parser with statement diagnostics, FIFO state exploration, independently implemented replay, annotated JSON graphs, a state limit, CLI, four protocol examples and the exhaustive small-model oracle comparison. Run:

```sh
python -m unittest discover -s tests -v
python rendeztrace.py analyze examples/dispatch.rv --json
python rendeztrace.py witness examples/dispatch.rv deadlock
python rendeztrace.py replay examples/dispatch.rv evidence/dispatch.deadlock.json
```

Nine tests passed, including comparison of all labeled edges and shortest terminal lengths on 9,261 models. The dispatch graph contained five states and four retained edges. The saved certificate reproduced the one-event stall. At a limit of three states the stall remains certified and completion is unknown. Compare the saved [graph](../evidence/dispatch.graph.json), [certificate](../evidence/dispatch.deadlock.json) and [bounded search output](../evidence/bounded.txt). Remaining gap to FDR's counterexample inspection is explaining exactly which choice separates two observed outcomes. A later comparison could isolate this choice on branching traces.

## V2 · Attribute an incomplete report to its source

The [independent review of V1](../reviews/ordinary.md) found two source programs with identical one-state JSON graphs. Both witnesses were absent. The focused CLI regression in `tests/test_provenance.py` reproduced the missing `program` key before the fix. Added the canonical SHA-256 of the parsed source to every graph and used it for the embedded certificates. The graph and witness schema changes are additive with respect to existing fields.

Run `python -m unittest discover -s tests -p test_provenance.py -v`. The two differing programs now have distinct digests. Whitespace and comment edits produce identical graphs. Full and partial representations share the certificate's digest. [Captured limit-one outputs](../evidence/v2-provenance.txt). Ten tests passed at V2. Comparing outcomes still required reading complete traces by hand.

## V3 · Identify which partner choice forces the outcome

Added the `fork` command, an original pressroom model with an independent clock, and paired replayable certificates. This targets the documented FDR comparison gap of locating choices in a counterexample. Initial CLI regressions for fork detection, single-outcome or incomplete search, and certificate export failed on the previous command set. The finished tool scans the state graph backward and marks a state forced only if it is terminal or every enabled move is accounted for and leads to the same forced outcome. It retains the shortest continuation for that outcome. The forward BFS discovery order then selects the earliest state with a completion-forcing and deadlock-forcing alternative. An unaccounted successor never establishes a guarantee.

Run from this directory:

```sh
python rendeztrace.py fork examples/pressroom.rv
python rendeztrace.py fork examples/pressroom.rv --json
python evidence/check_forks.py
python -m unittest discover -s tests -v
```

Thirteen tests passed. The [pressroom trace](../evidence/v3-pressroom.txt) identifies the choice at event two. Each branch of the [export](../evidence/v3-pressroom.json) replays. A separate check enumerated maximal histories with the V0 suffix oracle, labeled every state/action by observed terminal outcomes, and compared those labels to the solver. In 500 seed-1512 programs, it enumerated 4,121 maximal schedules. Of 1,510 states with multiple enabled moves, 372 had alternatives forcing opposite outcomes. All 254 mixed programs agreed on fork existence, minimum prefix length, branch guarantees and replay. [Oracle results](../evidence/v3-oracle.txt).

The report gives one earliest pair and one shortest conditional continuation per selected move. Other partner choices, later decisive states, and larger input languages remain outside that report. The independent semantic checks cover the recorded finite examples and bounded generator.
