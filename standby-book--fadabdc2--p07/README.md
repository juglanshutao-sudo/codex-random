# Standby Book

**Which cues move if tonight’s fade takes five seconds?** Give the desk a flat cue sheet and the GO times recorded during rehearsal. Standby Book reports the trigger source, action interval and confirmed overlaps for each cue. It keeps an actor-dependent call such as `GO(S20)+3.250` relative until you supply that call’s time.

```sh
python3 -B standby.py run examples/platform.csv --go S10=0 --go LX30=22
python3 -B standby.py run examples/platform.csv --go S10=0 --go S20=14.6 --go LX30=22 --format csv > rehearsal.csv
python3 -B standby.py compare examples/platform.csv examples/platform.csv --before-go S10=0 --after-go S10=0 --after-duration LX11=5
python3 -B verify.py
```

The first run places the window cue at 3.250–6.750 seconds inside the rain sound’s 0–18 seconds. The departure-board cue follows at 6.750. In the second run, the motor sound starts at 17.850 because the actor’s latch action prompted a GO at 14.600. In the comparison, extending LX11 from 3.5 to 5 seconds moves V12 forward on the clock by 1.500 seconds. The separate latch sequence keeps its own call.

## Prepare a sheet

Use UTF-8 CSV, one cue per row, in playback order. The first row is a manual sequence head. The previous row’s `next` determines how each subsequent cue fires.

| Column | Entry |
|---|---|
| id | Stable unique number or identifier with letters, digits, underscores, dots or hyphens. Start with a letter or digit. |
| label | Cue name for the crew. |
| point | Optional spoken line, physical beat or call note. Quote CSV fields containing commas. |
| pre_s | Time from trigger to action. |
| duration_s | Action length, including 0 for an instantaneous action. |
| post_s | Delay measured from trigger for a continue. Use 0 otherwise. |
| next | `continue` fires the next row after post_s, `follow` at action completion, `manual` hands the next sequence to the caller. End with manual. |

All input times use nonnegative seconds, up to nine integer digits and millisecond precision. `--go ID=seconds` assigns a manual head an elapsed show-clock time. Repeated flags may name different heads. An omitted GO, including the first, starts a symbolic clock. Multiple sequences can run concurrently. Recorded GO times must follow the order of the manual heads and may tie. Automatic triggers from an earlier sequence can land later than a subsequent GO.

## Replay the caller’s observations

Record manual GO times in a UTF-8 CSV with the header `id,go_s`. Save a partial log when some calls depend on actor movement. Reload the same cue sheet with a completed log after the run.

```sh
python3 -B standby.py run examples/platform.csv --calls examples/calls-partial.csv
python3 -B standby.py compare examples/platform.csv examples/platform.csv --before-calls examples/calls-partial.csv --after-calls examples/calls-complete.csv
python3 -B standby.py compare examples/platform.csv examples/platform-reblocked.csv
```

The partial log puts the unrecorded S20 between S10 at 0 and LX30 at 22 seconds. S22 must therefore start between 3.250 and 25.250 seconds. With S20 recorded at 14.600, S22 starts at 17.850. Text names the bounding manual calls. JSON and CSV provide absolute `earliest_*` and `latest_*` values for every trigger, action start and action end. Bounds are inclusive. Before the first recording the lower bound is show time zero. After the last recording the upper bound is open (JSON null or empty CSV cell). GO order permits calls in the same millisecond. Unknowns sharing a window must still respect the calling order.

You may supplement a saved log with individual `--go` flags. Duplicate entries are rejected. The reblocked example reverses two entire cue sequences. Its report identifies S20 as the new first GO and S10 as the new second GO even though their local timings match. Positions are numbered among manual heads shared by both editions.

## Read and compare

Text shows seconds. CSV and JSON store integer milliseconds, and their `relative_to` column/field identifies the unrecorded GO. An empty CSV cell or JSON null denotes the show clock. The inclusive start and exclusive end describe an action interval. Only positive intersections count as overlaps. JSON lists the exact pairs and boundaries; CSV supplies the cue rows. Cross-clock intersections involving unresolved calls are unassessed. The CSV is an analysis export; the smaller seven-column input sheet remains the editing source.

Use two different CSV paths in `compare` to inspect a reorder, change of source, edit, addition or deletion. Put recorded times and duration overrides on each side independently. Changes are keyed by ID. A numeric delta is available in JSON when both times use the same clock. Resolving a previously unknown GO shows both expressions. `--help` and each subcommand’s help list the options.

## Boundaries and provenance

Python 3.10+, standard library only, verified under CPython 3.12.14. The noninteractive CLI analyzes one linear list of finite cues. Nested groups, pauses, loops, disarmed cues, jumping the playhead, equipment execution, actual media playback and native QLab workspaces are outside this model. The overlap listing examines cue pairs, so work grows quadratically with sheet length. Intended for rehearsal paperwork. The illustrative platform scene and acceptance scripts are original. Original code, examples and notes may be used under the MIT terms in LICENSE. QLab documentation and UAF material retain their publishers’ rights. No media, guide extracts, or QLab showfiles are bundled.

See [source observations and example inputs](docs/references.md), [stage record](docs/stages.md), [sample operator sheet](evidence/calling-sheet.csv), and [changed cues](evidence/retime.json). Tools used were Python, shell, source search and web document retrieval.

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
