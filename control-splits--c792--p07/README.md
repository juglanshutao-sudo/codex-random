# Control Splits

Review an individual orienteering course from an IOF XML 3.0 ResultList. Each leg shows its fastest measured time, tied ranks, seconds behind the fastest runner, and why any measurements are unknown. The JSON report records the cumulative endpoints behind each calculation.

## Run a debrief

Python 3.10 or newer is the only runtime dependency. From this directory run:

```sh
python splits.py examples/pine-hollow.xml --list
python splits.py examples/pine-hollow.xml --group 1
python splits.py examples/pine-hollow.xml --group 1 --json > review.json
python -m unittest -v
```

For your own export, use `--list` to find the class, race and assigned course you want, then pass its number with `--group`. A single group is selected automatically. A person’s own course assignment takes precedence over the class course. Results for team events, score courses and relay legs are outside this workflow. For a verified course whose OK finishers supply no unique sequence, append the station codes in race order, for example `--controls 31 45 31 80`. Confirm the course with the organizer before using this override.

## Reading the Pine Hollow practice

The bundled event is synthetic. Its XML validates against the IOF schema. The course visits station 31 twice. Inez missed the first visit. Her additional punch at 31 supplies no course time. Her later visit is the fourth SplitTime record (185 s), so her leg from 45 (145 s) took 40 s, the fastest observed. Asha took 45 s on the same leg and finished 5 s behind that benchmark. The finish table gives Inez a known loss of 1 s across three of five legs. A complete-course comparison for her is unknown. [Example output](evidence/pine-hollow.txt) · [Auditable JSON](evidence/pine-hollow.json)

## Calculation policy

- Comparison covers one class, race and assigned course. The default sequence requires agreement among nonempty OK finisher split lists and the declared number of controls when available. Different explicit course IDs or race numbers form separate groups.
- Each split carries time elapsed from the start. Leg seconds equal the current endpoint minus the immediately preceding course endpoint. Start is zero. Finish uses the reported Result/Time in seconds. If this value includes a penalty or timing adjustment, the final difference includes that adjustment. Use elapsed-time results when evaluating physical finish speed.
- Status OK, MissingPunch and DidNotFinish may supply measured legs. A DidNotFinish record has no eligible finish leg. Other statuses stay visible with unknown ranks and loss. These are training ranks. A partial runner can set the benchmark on a measured leg.
- An explicit Missing record consumes one visit even when it contains a stray time. Additional records consume no course visit and stay in the JSON. An OK punch lacking a time still consumes its visit. In a partial card that omits records, every possible ordered assignment must agree on a punch’s position before its time is used. Unmatched or ambiguous intervals stay unknown. A partial card matching a different fork by coincidence cannot be identified from timings alone. Confirm course assignments.
- Negative, absent or invalid times yield unknown endpoints. All times participating in a backwards-clock pair are quarantined. Equal endpoints produce an unranked zero-duration leg at the recording resolution. Input supports decimal elapsed seconds through 12 fractional places and up to 10¹² seconds. Decimal arithmetic preserves ordinary split precision.
- Competition ranking gives 1, 1, 3 for two joint leaders. Loss means seconds behind the fastest measured time on that leg. Unknown legs never contribute zero to a complete comparison. The text shows how many legs contribute to each known sum. JSON uses decimal strings for seconds and null for unknown values.
- A Complete list (the IOF default) contains the full field. Snapshot reports carry a provisional label. Standalone Delta files contain only changed records and require an accumulated full-field export before ranking.
- JSON identifies runners by class, person and result ordinals (one-based). Endpoints follow the route in order, from start through finish. SplitTime ordinals count every original result split, including additional punches. The file hash identifies the exact input. Parse support covers individual IOF results with the official namespace. The parser checks the fields it uses and leaves full schema validation to the optional check below.

See the [source-backed workflow](docs/research.md), [stage record](docs/iterations.md) and [MIT license](LICENSE).

## Compare two runners across a missed punch

Use the runner IDs printed in the group summary. The first ID is the runner being assessed, the second is the comparison runner. Use `--json` on the same command to include both source trails.

```sh
python splits.py examples/pine-hollow.xml --duel C1/P3/R1 C1/P1/R1
```

Inez and Asha both have reliable cumulative times at station 45. Inez took 145 s from the start, Asha 125 s. The report assigns their 20 s difference to the entire two-leg interval. Three later legs can be compared individually, and Inez reached the finish 10 s later in elapsed time. A positive difference means the first runner took longer. A skipped station can change the distance traveled within an interval. [Two-runner report](evidence/pine-duel.txt) · [Endpoint evidence](evidence/pine-duel.json)

If either runner lacks a finish, the comparison ends at their last shared timed checkpoint and reports the remaining count of course legs. Repeated stations retain visit numbers throughout. A shared interval with equal endpoint times for either runner is flagged below timing resolution.
