# Development record

## V0 • Separate trigger and action clocks

Wrote the [charter](charter.md) before implementing the sheet reader. The spike ran three absolute events and two relative events. A follow at 3 seconds coincided with the first action while the preceding continue had already fired at 1 second. A fresh actor-dependent GO retained its own origin. Run `python3 -B evidence/spike.py`; observed output is in evidence/spike.txt.

## V1 • Rehearsal sheet, trace and retime comparison

Implemented integer millisecond cue evaluation, strict seven-field CSV ingestion, manual GO anchoring, source tracing, same-clock interval intersections, text/CSV/JSON outputs and stable-ID before/after comparison. Independent verification schedules trigger, start and end events in a heap. It never calls the main evaluator for expected times. 200 fixed-seed sheets compare all three event times, each pairwise intersection and results with one GO withheld. CLI cases check the official timing vectors, cue reorder changing a sequence head, bad inputs, anchoring and a 1.5-second duration change.

Executed on CPython 3.12.14:

```sh
python3 -B verify.py
python3 -B standby.py run examples/platform.csv --go S10=0 --go LX30=22 --format csv > evidence/calling-sheet.csv
python3 -B standby.py run examples/platform.csv --go S10=0 --go LX30=22 --format json > evidence/trace.json
python3 -B standby.py compare examples/platform.csv examples/platform.csv --before-go S10=0 --after-go S10=0 --after-duration LX11=5 --format json > evidence/retime.json
python3 -B standby.py run examples/qlab-sequences.csv --go 1=0 --go 21=10 > evidence/tutorial-replay.txt
```

All commands exited 0. No external dependencies. Operator-run platform example and source-derived tutorial inputs are retained in examples/. Remaining boundaries include flat finite sequences, no media engine comparison, and unresolved cross-clock overlap. At V1 these checks awaited an independent reviewer.

## V2 • Independent review and whole-sequence reorder

The delta reviewer reproduced the two official traces and independently verified the half-open overlap boundaries and published exports. Their whole-sequence swap returned `No changes.` and JSON `[]` in V1. I reproduced both outputs using examples/platform-reblocked.csv. The defect was in revision reporting: each cue retained its ID, source and offset, but the operator had to reverse the first two manual GO calls. [Independent review](reviews/P07-delta.md)

Compare now reports the old and new 1-based positions among heads that require a manual GO in both editions. Newly added or removed heads do not by themselves imply a reorder of the shared heads. The original and reblocked sheets report S20 moving 2 → 1 and S10 moving 1 → 2. LX30 stays third. Identical sheets return an empty change list. The original event-oracle checks and the new regressions passed with `python3 -B verify.py`.

## V3 • Recover the range of an unrecorded call and replay a desk log

The UAF calling workflow ties GO to physical action. The original report preserved the latch cue as an unknown clock even though the desk already had the calls on each side. Reused the nondecreasing manual call order enforced by V1. Two scans locate each missing head’s nearest preceding and following observation. Adding cue offsets gives tight per-event earliest/latest values. The uncertainty is measured on the show clock; action intervals retain their half-open semantics. These are marginal bounds for an individual event, and do not establish arbitrary cross-clock overlap.

Added `--calls`, `--before-calls` and `--after-calls` to reload a crew’s saved manual observations; both files and flags use the same timeline validation. A synthetic desk rehearsal of the original platform scene used examples/calls-partial.csv before logging the latch and examples/calls-complete.csv afterwards. The first trace bounds S22’s action start at 3.250–25.250. The completed trace places the action at 17.850–23.850 and confirms an overlap with LX30 from 22.500 to 23.850. Output comparison names exactly S20, LX21 and S22.

Reproduced 2026-12-02 with CPython 3.12.14:

```sh
python3 -B verify.py
python3 -B standby.py compare examples/platform.csv examples/platform-reblocked.csv --format json > evidence/reblocked.json
python3 -B standby.py run examples/platform.csv --calls examples/calls-partial.csv --format csv > evidence/calling-sheet.csv
python3 -B standby.py run examples/platform.csv --calls examples/calls-partial.csv --format json > evidence/trace.json
python3 -B standby.py run examples/platform.csv --calls examples/calls-complete.csv > evidence/desk-replay.txt
python3 -B standby.py compare examples/platform.csv examples/platform.csv --before-calls examples/calls-partial.csv --after-calls examples/calls-complete.csv --format json > evidence/observed-call-impact.json
```

All commands exited 0. Acceptance now exercises saved-log/flag equivalence, conflicting duplicate records, unbounded and tied bounds, exact aggregate impact, and exhaustive enumeration of legal millisecond GO times in a bounded five-tick interval. The previously reviewed V1 exports have been regenerated with the additional fields. The desk rehearsal is simulated. No stage manager has tested these revisions on a live show.
