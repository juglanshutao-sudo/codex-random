# Executable model API

Run the delivered example from this project's root:

```bash
python3 -m history_witness check examples/custom-counter.jsonl --allow-plugin --witness artifacts/counter.json
python3 -m history_witness replay artifacts/counter.json --allow-plugin
```

The `python:examples.custom_counter:make_model` identity imports a module and calls
its zero-argument factory. The factory must return `history_witness.models.Model`.
CLI use requires `--allow-plugin` because the history can otherwise request
arbitrary installed Python code. This is a trusted-code extension, not a sandbox.
The core library API assumes its caller intentionally chose its model.

Implement:

```python
from history_witness.models import Model, Transition

class Counter(Model):
    def initial(self, initial_json):
        return initial_json

    def validate(self, operation):
        # Raise HistoryError for unsupported names/arguments.
        ...

    def transitions(self, state, operation):
        # Pure, finite iterable of unique (state, result) alternatives.
        # Never mutate the supplied state or operation's arguments.
        yield Transition(state + operation.args["delta"], state)
```

The runnable example includes actual validation; the fragment above only shows the
interface. State and result must be JSON data. `operation` is a frozen `Operation`
record with `id`, `client`, `name`, `args`, `call`, `end`, `terminal`, `status`,
`result`; nested JSON arguments still must be treated as immutable. The model
represents successful object semantics. Framework code handles `fail` as no effect;
`info`/pending may use any successful transition or be omitted. No transition means
this operation cannot legally occur in the current state. All possible transitions
must be enumerated finitely; missing alternatives could produce a false negative.

Memoization always uses the complete canonical JSON state and selected-op bitset;
plugins cannot accidentally supply a lossy hash. State equality is exact, including
JSON type distinctions. Non-JSON custom object state is intentionally unsupported.
State-machine semantics must be deterministic given the state and operation *or*
fully enumerate nondeterministic alternatives. Plugins never receive automatic
partitioning. They may have hidden external side effects only at the cost of
violating this contract; the checker cannot prove a plugin specification correct.

Plugin witnesses store the chosen post-state at every step, so two transitions
with the same returned value but different states remain unambiguous. Replay checks
that this precise transition exists. Its report says
`independent_builtin_evaluator:false`: plugins reuse the plugin's sequential
semantics. Built-in replay uses separately written direct evaluators and has no
search, cache or partition dependencies. A standalone plugin certificate still
requires the same trusted plugin code; package/version its model separately when
sharing it.

## Recording an implementation

`Recorder.call(client, name, args, function)` records a call before executing the
function and an `ok` response after it returns. The one-process recorder uses a
lock around timestamps/events so record order is coherent. Initial state and each
argument/result are validated JSON value snapshots at their recording boundary;
subsequent caller reuse cannot change past events. `history()` and the `events`
view copy the complete captured prefix under that lock, so separate returned
snapshots cannot mutate each other or the recorder. The ordinary function return
value keeps its identity; only the recorded result is copied. JSON containers in a
returned History are caller-owned data, not a read-only object graph. Unsupported
response data raises a capture error and retains an `info` event, never a known
no-effect `fail`. Callers must not concurrently mutate an object while its value is
being captured; the recorder does not lock application-owned objects. Exceptions are `info`
by default, since a failure can happen after a side effect. `KnownNoEffect` is an
explicit adapter assertion and records `fail`.

```python
from history_witness.record import Recorder
recorder = Recorder("cas-register", 0)
recorder.call("worker-1", "write", {"value": 7}, lambda: register.write(7))
recorder.history().write("history.jsonl")
```

Use distinct logical clients per concurrent caller; after an exception with unknown
effect, stop that client's session. `history()` validates this. External networks,
weakly ordered native memory and unsynchronized clocks require an appropriate
recorder contract; this adapter only demonstrates real Python threads in one process.
It does not model storage durability or retry idempotence automatically.
