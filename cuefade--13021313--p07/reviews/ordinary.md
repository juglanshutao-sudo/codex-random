# P07 ordinary independent review

Reviewer: P06 project owner, separate from Cuefade author. Reviewed 2026-12-01. Frozen P07 V1 was read exclusively from Git tree `d3196a392e4eb12d23c3f3d2fc5fd40f1206e95a` (Python 3.12.14). Software rehearsal only.

## Reproduction

Extract the project with `git archive d3196a392e4eb12d23c3f3d2fc5fd40f1206e95a cuefade--13021313--p07`. From that extracted directory, ran `python3 -B cuefade.py compile examples/last-ferry.json ../ferry-replay`, `python3 -B cuefade.py replay ../ferry-replay/frames.csv 627`, `diff -rq ../ferry-replay evidence/v1/ferry`, and `python3 -B -m unittest discover -s tests -v`. The three exported files were byte-identical, the replay gave time 500 and channels 72/96/32, and all six tests passed.

Independently authored a two-channel score, with A at address 1, B at 512, initial levels 0 and 10. At 0 ms fade to A=3, B=0 over 4 ms. At 1 ms fade A to 0 over 4 ms. At 3 ms fade B to 8 over 3 ms. Use duration 7 ms and step 2 ms. The 0/2/4/6/7 ms output levels were (0,10)/(1,5)/(0,4)/(0,8)/(0,8). A started its interruption at exactly 3/4, B continued under the old source until the handoff at 5/2. Replay at 1 and 3 ms held the preceding frame. A separate 2 ms show placed both 0.5 and 1.5 exactly on a sampled instant; output was 1 and 2. Call text, scene semantics and address order match the manual.

Four invalid-score probes (duplicate address, equal cue timestamps, Boolean step, fade beyond endpoint) all exited 2 and left no published directory. Replay rejected a nonzero first timestamp, a duplicate timestamp and an output level of 256.

## Required repair

Malformed header names are accepted, causing silent data loss. Create a CSV with `time_ms,U1.001 A,U1.001 A` and data row `0,12,240`. Replay at 0 exits 0 with only A=240. More severely, the header `time_ms,time_ms` with `0,240` returns `{"time_ms": 240}` for the request at zero. A blank channel name is also accepted. Validate a real export header, including unique channel names/addresses and the reserved timestamp field, before constructing a dictionary. Require clean exit 2 and verify an ordinary exported file still replays. Useful documentation adjustment: record the header contract alongside frame replay. A repeat of this probe is needed before final acceptance.

Overall the authored sample, fractional handoff, half-up, export and error paths tested here behave as specified. This review requests changes to malformed-file replay.
