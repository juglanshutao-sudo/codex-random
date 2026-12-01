# RendezTrace · 会合轨迹机

Which listener took the job that left the dispatcher waiting? Write a finite protocol, explore every ready sender–receiver pairing, and replay the shortest schedule to each reachable outcome. Each event names both participants, which matters when several processes use the same channel.

## Try the dispatch protocol

From this directory with Python 3.8+ and its standard library:

```sh
python rendeztrace.py analyze examples/dispatch.rv
python rendeztrace.py witness examples/dispatch.rv deadlock > deadlock.json
python rendeztrace.py replay examples/dispatch.rv deadlock.json
python rendeztrace.py analyze examples/dispatch-fixed.rv
```

The original can finish in three events. If Display takes the first job, Dispatch waits for a ready signal and Worker waits for a job. Replay identifies the two waiting actions after one event. The repaired model uses different channels for work and notice, and all reachable schedules finish. Try editing either file, then re-run the analyzer.

## Write a model

Declare one sequential process per line. The name before the colon identifies the process. Actions to its right run left to right. Identifiers use ASCII letters, digits and underscores and start with a letter or underscore. Case matters. An empty action list declares an already-finished process. At least one uniquely named process is required. Blank lines and text from `#` to end of line are ignored.

```text
Requester: !order ?receipt
Cashier:   ?order !receipt
```

`!order` offers to send on channel `order`. A different process must simultaneously offer `?order`; one event advances both by one action. Channels arise from the action names. Each legal pairing is a separate choice, including two receivers waiting on the same channel. Processes have no private steps, buffers, variables, loops, data values or channel closing. Each schedule is finite since every event consumes two actions.

## Read the result

```sh
python rendeztrace.py analyze examples/diamond.rv --json > graph.json
python rendeztrace.py analyze examples/dispatch.rv --limit 3
python -m unittest discover -s tests -v
```

A state is a vector of consumed-action counts in declaration order. Node zero is the initial state. JSON edges identify source and destination node IDs, sender, receiver and channel. Independent orders can converge on one vector. A complete state has consumed all actions. A deadlock has pending actions and no legal event. For broken wait orders see [the crossed protocol](examples/crossed.rv).

The default budget retains 10,000 states. An exhaustive graph can prove an outcome unreachable. In a truncated graph, `omitted_edges` counts outgoing events from retained states to omitted states. Null witnesses then mean unknown. A printed witness still proves reachability. The analyzer uses FIFO breadth-first discovery, testing all retained states. When the budget fills, it admits no more states. No omitted state precedes a retained state at a smaller distance, so a returned shortest terminal witness remains shortest. Ties follow declaration order. The cap counts states, so reports can contain more edges than the cap.

Replay checks the normalized model digest, verifies each pair against both current actions, advances the counters, and checks both the terminal vector and outcome independently of search. It certifies that the schedule works. Minimality follows from exploration. Moving or editing comments and whitespace leaves the digest intact. Reordering declarations changes the vector convention and digest.

| Command result | Exit code |
|---|---|
| Exhaustive analysis, requested witness found, or replay verified | 0 |
| Requested outcome unreachable in exhaustive search | 1 |
| Syntax, file, option or certificate error | 2 |
| Truncated analysis or requested witness unknown within the state budget | 3 |

[Design and source comparisons](docs/design.md) · [Stage record](docs/stages.md) · [Example graph](evidence/dispatch.graph.json)
