# JSONL contract and CLI behavior

## Input

Every nonblank line is one UTF-8 JSON object. Duplicate object keys, NaN/Infinity,
unknown fields, unknown operation names, unmatched/repeated responses, duplicate
invocation IDs, overlapping calls by the same logical client and decreasing clocks
are rejected. Limits are 16 MiB per history, 1 MiB per line, 2,000 operations and
80 levels of JSON nesting. No automatic sorting, repair or inferred invocation is
performed. Blank lines are ignored.

First record:

```json
{"type":"meta","format":"history-witness/v1","model":"cas-register","initial":0,"clock":"logical"}
```

`model`, `initial` and `clock` are mandatory. Optional `description` is informational.
`clock` is `logical` or `monotonic_ns`. Events must already have a total order from
one recorder/shared clock. Equal integer timestamps are ordered by their position
in the file. The checker uses event positions, so no floating point rounding changes
precedence. A call is concurrent with another call unless one **object response**
appears before the other's invocation. The render deliberately uses event order,
not duration; original nanosecond times remain in the history and certificate.

```json
{"type":"invoke","id":"w","client":"worker-1","time":0,"op":"write","args":{"value":7}}
{"type":"info","id":"w","client":"worker-1","time":1,"reason":"timeout"}
{"type":"invoke","id":"r","client":"worker-2","time":2,"op":"read","args":{}}
{"type":"ok","id":"r","client":"worker-2","time":3,"result":7}
```

Invocation fields: `type,id,client,time,op,args`; response fields:
`type,id,client,time` and `result` for `ok`. An `ok` result must be present even when
it is JSON null. `reason` is optional on `fail` and `info`; `note` is optional on all
events. IDs and client names are nonempty strings up to 256 characters. Each ID is
unique for the whole history. Timestamps are nonnegative integers (booleans excluded).
Arguments are objects. Every sequential logical client has at most one outstanding
operation; an unresolved call ends that client's recorded session. Use a new logical
client for a retry. Do not drop the uncertain earlier operation.

| Event | Effect convention | Search treatment |
| --- | --- | --- |
| `ok` | Known completed operation and observed result | Required step; exact result checked |
| `fail` | Adapter explicitly guarantees no effect | Required no-op, with recorded real-time interval |
| `info` | Effect unknown; e.g. transport timeout | Optional successful completion anywhere after invocation, with response appended after history; or delete |
| No response | Still pending | Same completion/deletion alternatives as `info` |

An `info` event is observational metadata, not the object response. It never closes
the operation's effect interval. The example above must include `w` before `r`,
despite the timeout record before the read. A CAS comparison mismatch is
`ok/result:false`; encoding it as `fail` loses the observation being tested.

## Built-in sequential models

States and values are JSON. Equality is exact canonical JSON equality: true and 1,
1 and 1.0, and missing-key/null conventions are not silently conflated. Object key
order is insignificant; list order is significant. Floats must be finite.

| Model | Initial state | Operation / args | Result / effect |
| --- | --- | --- | --- |
| `cas-register` | Any JSON value | `read {}` | Current value |
| | | `write {"value":v}` | null; replace value |
| | | `cas {"expected":a,"value":b}` | Boolean; replace only on exact match |
| `keyed-register` | Object of nonempty string keys | `read {"key":k}` | Value; absent keys read null |
| | | `write {"key":k,"value":v}` | null; set key |
| | | `cas {"key":k,"expected":a,"value":b}` | Boolean; atomic single-key comparison |
| | | `read_many {"keys":[k1,k2]}` | Object of all requested values at one atomic point |
| | | `write_many {"values":{"a":1,"b":1}}` | null; atomic assignment of every supplied key |
| `queue` | List, oldest first | `enqueue {"value":v}` | null; append |
| | | `dequeue {}` | `{"empty":true}` or `{"empty":false,"value":v}`; remove head if present |
| | | `peek {}` | Same result; no removal |
| `set` | List of distinct JSON values | `add {"value":v}` | true iff newly added |
| | | `remove {"value":v}` | true iff removed |
| | | `contains {"value":v}` | Membership boolean |
| | | `snapshot {}` | List sorted by canonical JSON representation |

Empty key lists/value maps and duplicate `read_many` keys are rejected. Set order is
a wire-format convention, not insertion order. Queue null is a valid element,
distinct from an empty queue. Unsupported operations are errors even when their
response is `fail` or they are unresolved.

## Output and limits

`check` writes full JSON to stdout. `--output` optionally persists it atomically.
Success includes a standalone witness; `--witness` writes that witness. On failure
or unknown, a `history-witness-no-certificate/v1` record replaces any old file at
the requested witness path, preventing an earlier success from being mistaken for
the current result. Inputs and output paths must be distinct.

Exit codes: 0 = witnessed success; 1 = exhausted nonlinearizability; 2 = budget
unknown; 3 = input/specification/I/O/certificate error. `minimize` returns 0 for proved `one_minimal` or
`dependency_closed_one_minimal`; otherwise 2. `verify-reduction` returns 0 for a
verified advertised claim, 2 for budget unknown, and 3 for an invalid claim.
See [declared dependency reduction](dependencies.md) for the additional format. `record`, `render`, `replay` return 0 on
success, 3 on errors; replay may return 2 on its wall budget.

Defaults: 200,000 expanded states, 1,000,000 transition work units, 10 seconds.
`--max-states`, `--max-steps`, `--max-seconds` are independent nonnegative caps.
A work unit counts one candidate attempt and each yielded model transition;
rejecting an observed result still costs work. Zero seconds gives `unknown` even
for an empty history. A zero state cap still permits the trivial empty-history
goal; any required work needs a state. The state cap bounds expanded nodes, not RAM
bytes. The input bounds and state cap do not amount to a hard heap/RSS cap.

The Python core checks a cooperative monotonic deadline before/after expansion,
including partition/precedence preprocessing. User model code can block that call.
The CLI therefore runs search/replay in a spawned child and terminates it at the
wall deadline; spawn time is included. Process termination and output delivery have
small OS scheduling overhead. Input loading and output rendering are outside this
search deadline and have separate input limits. Time values are finite; NaN/negative
budgets are errors. No timeout is mapped to a pass or an exhausted failure.

A failure report contains bounded rejection samples and one deepest legal prefix.
Samples help diagnosis; they do **not** encode the exhaustive proof. Exhaustion is
claimed only after the finite DFS (or one legal independent component) finishes.
