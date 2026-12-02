# Timewitness · 工期约束证书

Give a shift planner or release coordinator a list of named events and limits on the delay between them. Get one legal schedule, the tight range for each event relative to a chosen origin, or a contradiction that cites the rules responsible.

## Run

Requires Python 3.9+ and its standard library. From this directory run:

```sh
./demo.sh
python3 timewitness.py solve examples/press.json > /tmp/press-report.json
python3 timewitness.py verify examples/press.json /tmp/press-report.json
python3 -m unittest discover -s tests -v
```

The original press handoff example gives proof a direct slot of [2, 8]. A three-tick minimum plate change and a press cutoff at tick 9 tighten proof to [2, 6]. Archiving can happen any time from tick 6 onward. The unattached courier can be assigned any time. Each endpoint is attainable individually; picking arbitrary values from different windows can violate a rule. Use the supplied joint schedule when all event times must work together.

## Write a network

A JSON object has three fields. `events` is a nonempty list of unique nonblank names. `origin` names the event to set to zero. `constraints` lists rows of the form `{"id":"plate-change","from":"proof","to":"press","min":3,"max":5}`. IDs are nonblank and unique. Each row means **min ≤ time[to] − time[from] ≤ max**. Use integer ticks in a common unit, including negative counts. A single null drops that side of a row. Use an empty constraints list for free events. Inverted bounds express an inconsistent pair of requirements and yield a conflict certificate. Extra fields, duplicate JSON keys, booleans and fractional ticks are rejected.

Feasible output has a normalized `schedule` and `windows`. In a window, a null minimum or maximum denotes an unbounded side. In infeasible output an edge cites its original `label` and `side`. It means time[end] − time[start] ≤ weight. Adding the returned edges cancels all event times, giving 0 ≤ a negative sum. The selected conflict is deterministic for the same rules. Other independent conflicts can exist.

Both mathematical outcomes exit 0; inspect `status`. An invalid input, unreadable file or rejected verification exits 2 with a diagnostic on stderr. To rebase all windows to another event, change the input origin and solve again.

## Explain one deadline

```sh
python3 timewitness.py explain examples/parallel.json proof max > /tmp/proof-max.json
python3 timewitness.py verify examples/parallel.json /tmp/proof-max.json
python3 timewitness.py explain examples/parallel.json proof min
python3 timewitness.py explain examples/parallel.json archive max
```

In the first report, `arrival.max` gives dock → press at 12 and `plate.min` gives press → proof at −3. Together they cap proof at 9. The accompanying schedule places proof at 9, so a tighter deadline would exclude a legal appointment. For the lower endpoint, proof → press at 6 and press → dock at −5 sum to 1 in the opposite direction, giving a minimum of −1. The two explanations include distinct schedules, one per attainable extreme.

Finite explanations contain the ordered original edges, their signed `sum`, the displayed `value` and an attaining schedule. The path for the origin itself is empty and sums to zero. An unbounded endpoint gives a feasible base schedule and a `cut` of event names containing the origin and excluding the queried event. For an unbounded maximum, increase all times outside the cut by any common nonnegative amount. For a minimum, decrease them. The verifier checks each original row for edges that would prohibit this shift. It checks finite explanations by summing original edges and testing the supplied schedule even when alternate tight paths exist. Both forms take linear time to replay in the number of events, rows and supplied proof steps. Explaining a bound on an infeasible network returns the usual global contradiction instead.

## Real input and project record

A release coordinator's published baseline is PEP 745's dated list of actual releases. The demo imports five successive dates from that list, converts adjacent dates to exact delays, and reconstructs July 8 to October 7, 2025 as 91 days. All four intermediate constraints and both endpoints of every window can be replayed by machine. This is a retrospective check on a published workflow. No interviews or productivity measurements were performed. [Data, sources and comparison](evidence/sources.md)

Two difficult cases drove the design: unreachable events must keep unbounded windows even when a witness assigns a concrete time, and parallel rules must retain the exact bound responsible for a cycle. The initial uncertainty was whether cycle reconstruction would pick the correct cutoff when a loose rule shared endpoints. The V0 fixture tests this directly. Acceptance requires a source-labelled negative loop in a disconnected component, correct one-sided and two-sided windows, and agreement with an independent exhaustive oracle for all bounded fixtures. [Development record](evidence/stages.md)

## Implementation limits

Each upper bound gives a directed arc; each lower bound gives a reversed, negated arc. Bellman–Ford from an implicit source yields a feasible potential or a negative cycle. The solver uses that potential to reweight arcs for two Dijkstra passes. Their distances recover tight upper and lower limits relative to the origin. Construction and solving take O(VE + (V + E) log(2 + E)) time in the unit-cost integer model. This includes O(E log(2 + E)) to sort parallel labelled bounds and O(E log(2 + E)) for lazy heap updates. Storage is O(V + E). The verifier checks the proposed schedule against every original row, then independently reconstructs tight windows using bounded-length dynamic programming. It verifies a conflict by replaying only the cited row sides and their sum. Scope is integer difference constraints. Resource allocation, alternative task orderings, working-day calendars and strict inequalities need other modeling.
