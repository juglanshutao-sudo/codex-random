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
