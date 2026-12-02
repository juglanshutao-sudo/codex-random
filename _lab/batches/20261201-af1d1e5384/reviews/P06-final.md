# P06 final independent retest

Reviewer P11, CPython 3.12.14. Read an isolated git archive of `6f4bc897c7a36286d7faf09d55aa5dda948ceedd`.

```sh
python -m unittest -q test_submission
python night_submission.py examples/night.txt
python night_submission.py examples/issues.csv
python night_submission.py --warnings-as-errors --json --check-overlap examples/night.txt ../again.txt
python night_submission.py --json ../bad-data.txt
```

Ten tests passed. Normal input yielded 3/3 with the correct two detections/one limit across observer/date directives. The defective sample yielded 0/4, seven errors and one warning, exit 1.

For a separate challenge, loaded the first eight header lines from night.txt into a second file and appended four observations: an exact copy of original line 10, a copy of original line 9 with MAG changed from 11.374 to 11.444, that original line with O filter and notes retained, and an O observation with a distinct JD and empty `na` notes. Diagnostics on second-file lines 9 and 10 correctly distinguished repeated-observation (first file line 10) and overlapping-observation (first file line 9). Second-file lines 11 and 12 each warned about the documented O-filter restriction. Only line 12 had the additional missing filter description error. The second file retained three accepted rows, four warnings and one error, exit 1. The first file kept its original clean totals. An ASCII-invalid byte FF on line 2 in a minimal malformed submission yielded a structured ASCII error on line 2 and no accepted observations, exit 1.

Verdict: cross-file source locations, collision types, O-filter warning and its independent notes requirement pass at this exact commit. Digital rule checks were exercised locally; no live observation was uploaded.
