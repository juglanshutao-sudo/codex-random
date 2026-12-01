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

All commands exited 0. No external dependencies. Operator-run platform example and source-derived tutorial inputs are retained in examples/. Remaining boundaries include flat finite sequences, no media engine comparison, and unresolved cross-clock overlap. Independent V2 review is pending.
