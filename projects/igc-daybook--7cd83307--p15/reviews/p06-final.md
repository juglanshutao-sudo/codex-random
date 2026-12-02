# Thermal Daybook final independent recheck

Reviewer /root/p06 audited the frozen 615ebeac candidate in /tmp/final-review/P15 on Linux x86_64, CPython 3.12.14. Entry SHA-256 f00da3064d9de4c07557330b65369acf4399320d611b4deca206d1f4de1b5374. **Pass for the documented local IGC audit. Both V1 findings closed.**

## Prior counterexamples

I ran the V1 fixtures from the previous independent review through daybook.py with new output directories. The late I redeclaration returned 2 and named line 4. Contradictory pending dates returned 2 and named both lines 2 and 1. Neither command created its destination. The invalid I field position and truncated-only B file also returned 2 without an export.

## Vertical-rate and gap checks

The public WeGlide record matched its fixed SHA-256 6cfe9ae149e49bce1daa05868047403cc57a4e205adebb9400319243ae4e425c. Independently of the project's checkers, I parsed all 1,593 raw B records, taking the integer hours/minutes/seconds and the two five-column altitude fields. For each consecutive pair I calculated the exact rational signed slope (height change divided by elapsed seconds), applied the strict magnitude threshold and mapped it to the actual pair of source line numbers. I compared every exported fix's source line, time, both altitudes and both slopes. Across four parameter choices, all slope signs/values and flags matched. Each gap produced empty slope cells at the new segment. At a 30-second gap and 5 m/s threshold, 1,591 intervals per channel covered 4,130 seconds with 41 total channel flags. At a 2-second gap, 688 intervals covered 1,376 seconds with 15 flags. The 30-second / 50 m/s case had zero flags. The reviewer-selected 3-second / 7 m/s case also matched row-for-row.

The step example’s output directory exactly matched the shipped two-file export. Both channels flagged +80 m/s on lines 4–5; the following +50 m/s sat at the strict boundary. It contained four eligible pressure intervals and two GNSS intervals, preserving pressure evidence across GNSS zero. Fifteen tests passed, including V, malformed and time-quarantined boundaries, fractional-second threshold equality and legitimate repeated-date controls. The single public flight does not independently establish sensor truth or reproduce a real misdated flight.

## Commands

From the frozen candidate:

```sh
python3 -B daybook.py /tmp/p06-review15/redeclare.igc --out /tmp/p06-final15/redeclare
python3 -B daybook.py /tmp/p06-review15/conflicting.igc --out /tmp/p06-final15/conflicting
python3 -B -m unittest discover -s tests -v
python3 -B daybook.py samples/rate-step.igc --out /tmp/p06-final15/step
diff -qr /tmp/p06-final15/step evidence/rate-step-export
python3 -B experiments/check_recorded.py /tmp/external-fixtures/flight.igc
python3 -B experiments/compare_rates.py /tmp/external-fixtures/flight.igc
python3 -B /tmp/p06-final15/probe.py
```

The last command ran a separate reviewer-owned fixed-column reader and invoked daybook.py with --gap/--rate pairs 30/50, 30/5, 2/5 and 3/7. Its outputs stayed outside the frozen project.
