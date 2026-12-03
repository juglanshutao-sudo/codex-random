# 验潮站共同基期 · RLR overlap

Compare relative sea-level anomalies at two or more tide gauges using exactly the same baseline months. This offline command reads PSMSL monthly RLR station files. It records which station and quality code broke a shared interval and gives every retained observation its departure from that station’s own baseline mean.

```sh
python3 overlap.py --demo --basis longest --output baseline.json
```

The included San Francisco and New York records span 48 months from January 1976. The strict rules retain 33 months in common. The longest shared run lasts 11 months, January–November 1976. San Francisco’s mean for those 11 months is 7024.090909 mm. New York’s is 6973 mm. In December the New York days field reads 99, so the strict baseline ends in November. [Saved report](demo/strict.json) · [Observations, attribution and reuse](data/README.md)

## Choose a baseline

Supply local station files, an inclusive month range, and one baseline policy. Each basename is the station identifier. Preserve PSMSL’s distinct numeric file names when downloading from its station pages. Use only monthly RLR inputs. Metric files have a different reference system, and annual records lack the monthly timestamps.

```sh
python3 overlap.py data/10.rlrdata data/12.rlrdata \
  --start 1976-01 --end 1979-12 --basis all \
  --allow-interpolated --format csv --output comparison.csv
python3 verify.py
```

| Option | Meaning |
|---|---|
| `--basis longest` | Select the longest continuous run of common months. An equal-length tie goes to the earliest start. |
| `--basis all` | Select every common month, including months in separate runs. |
| `--weighting observations\|calendar-months` | The default gives each accepted baseline observation one vote. Choose calendar-months to give each of the twelve month-of-year means one vote. |
| `--max-missing-days N` | Permit at most N ordinary missing days in a row. Default 0. |
| `--allow-interpolated` | Retain rows marked 99 in the missing-days column. |
| `--allow-attention`, `--allow-mtl` | Accept the individual 001 and 010 quality bits. A row marked 011 requires both permissions. |
| `--format json|csv` | JSON includes the policy, station input digests, break counts, runs and calendar. CSV gives one auditable observation row per station and month. |
| `--output PATH` | Atomically replace a report in an existing directory. Omit to write the result to stdout. |

Strict screening excludes all three optional classes. The inclusive demonstration permits only interpolation. All 48 months then qualify. [CSV example](demo/inclusive.csv)

## Read an audit

1. Check the JSON input hashes, calendar range, quality policy and selected baseline. Inspect the station-level documentation separately, especially when the PSMSL bulk file list carries a Y QC flag.
2. Each calendar entry records source level, missing-days code, original octal flag and every exclusion reason. An absent input row has null source fields. A recorded missing value preserves the original −99999. An unknown octal bit always excludes the month and remains visible for diagnosis.
3. `common` means all participating stations passed. `baseline` identifies the subset selected by the chosen policy. Counts by reason may overlap. `excluded_months` counts each affected station month once.
4. Under the default observation weighting, the reported mean is the arithmetic mean of included monthly values, with one vote per common baseline observation. For every eligible observation in the requested range the program subtracts its station baseline mean. When a partner is missing, a valid single-station anomaly remains available and `common` is false. For paired analysis use rows with `common` true. An excluded observation has a null anomaly. With zero common months the output records the reasons and null means. The integer month-of-year sums and sample counts reproduce both estimates exactly, before rounding to six decimal places.

RLR levels refer to a local benchmark. Compare departures in millimetres and keep absolute station datums separate. The seasonal cycle remains in the departures. Irregularly distributed baseline months can emphasize some seasons. These records alone cannot identify a global trend or isolate vertical land motion. [PSMSL RLR datum definition](https://psmsl.org/data/obtaining/rlr.php)

## Check the seasonal weights

For each candidate basis the JSON gives 12 sample counts, absent month numbers and a coverage status. See `candidate_coverage.all` and `candidate_coverage.longest`. The selected basis controls the station-level `seasonal_comparison`, which gives each month’s mean, both baseline estimates and their signed difference (equal-calendar-month minus observation-weighted). CSV includes the selected coverage, sample count for the row’s calendar month, missing month list, and difference.

In the actual strict 33-month baseline, June and October each occur four times and January occurs twice. Choosing twelve equal calendar-month weights lowers the San Francisco reference by 0.292929 mm and New York by 9.225379 mm. Both estimates use the same dates and station values. Under the strict longest policy, December has zero observations. An equal-month baseline then returns `incomplete_calendar_cycle` with null baseline means and anomalies. The report still contains the eleven selected input months, the ordinary mean and station quality diagnostics. If there are no common observations the status is `no_common_months`. [Observation and counterexample measurements](evidence/v3-seasonal.jsonl)

```sh
python3 overlap.py --demo --basis all --weighting calendar-months --output balanced.json
python3 overlap.py data/seasonal/A.rlrdata data/seasonal/B.rlrdata \
  --start 2000-01 --end 2001-12 --basis all --weighting calendar-months \
  --format csv --output seasonal.csv
```

When month `m` occurs `n[m]` times, each accepted observation receives weight `1 / N` under observation weighting or `1 / (12 × n[m])` under calendar-month weighting. The latter requires at least one observation from every calendar month, which may be drawn from different years. It represents a synthetic twelve-month cycle. Calendar-month coverage alone establishes neither the presence of a continuous complete calendar year nor stability across those years. Both methods retain the seasonal cycle in the reported anomalies. [Balanced CSV from the hand example](demo/season-balanced.csv)

## Evidence and scope

The observed workflow is PSMSL’s distribution of individual station records with quality flags, separate metric/RLR products and station notes. The decision to search for one common baseline is our design inference. Using different retained months can move the comparison origin. The difficult parts are decoding simultaneous quality bits without losing their provenance and applying one calendar intersection while retaining each station’s separate datum.

| Reference and material examined | Capability applied here | Remaining gap |
|---|---|---|
| [PSMSL station format notes](https://psmsl.org/data/obtaining/notes.php), “Metric and RLR Data Files” | Decode the four-place month centre, millimetres, missing sentinel and exceptional day code 99. | Reads local monthly files. Users select and download the records themselves. |
| [Complete PSMSL data set](https://psmsl.org/data/obtaining/complete.php), archive inventory and filelist layout | Preserve station IDs and file provenance. Screen independent series before intersecting their calendars. | Bulk station-level QC flags and benchmark notes require separate inspection. |
| [PSMSL flag change notice](https://psmsl.org/about_us/news/2016/flags_change.php), combined flags and adjusted MTL | Apply independent attention and MTL settings, even when the source code is 011. Preserve unknown bits for review. | A record can reflect a station-specific MTL adjustment. The program cannot judge its uncertainty. |

**V0 experiment.** Run `python3 evidence/probe.py` to repeat an independent count on the raw excerpt before using the full pipeline. Strict and interpolation-accepting settings gave 33/48 and 48/48 common months, with longest runs of 11 and 48 months. The count includes two months in which both stations recorded interpolation. V0 handled only these excerpts and two policies. [Probe result](evidence/probe-output.json)

**V1 measurement.** Run `python3 verify.py` to check both full reports against fresh CLI output; five hand-calculated months across the year boundary test 011, 99 and per-station means. Additional checks cover station order, shifting one datum, multiple longest segments, three stations, invalid input and an empty intersection. A separate run used both complete downloads over July 1854–December 2025. [Complete-series result](evidence/full-series-summary.json) · [Input hashes](data/sources.json)

**V2 response to independent review.** Against the [frozen V1 review](reviews/root-V1.md), we added 12 calendar-month counts for both candidate bases, a missing-month list and coverage status to the report. Running `python3 evidence/seasonal-check.py --stage v2` reproduced the reviewer's two-year example. Removing one June gave 23 common months, 6094.782609 mm at A and 6105.217391 mm at B. The longest run of 17 had means 6135.294118 and 6064.705882 mm. V2 exposed the changing seasonal representation. [V2 output](evidence/v2-seasonal.jsonl)

**V3 comparison.** Both estimators are now computed on the selected dates using exact rational arithmetic, and either can drive the exported anomalies. In the same two-year example both stations recover the hand-calculated 6100 mm with calendar-month weighting on either basis. With the real 11-month run, the equal-month estimator exposes the missing December and returns a null result. `python3 evidence/seasonal-check.py --stage v3` reproduces both station pairs and both choices of basis. `python3 verify.py` also checks that the two saved V2 and V3 measurements match a fresh run. [V3 output](evidence/v3-seasonal.jsonl)

Runtime is Python 3.10+ with its standard library under the Python Software Foundation License. Exercised with CPython 3.12.14. No package installation or internet connection is required to run or verify the included reports. [Python license](https://docs.python.org/3/license.html)

[独立初审、修正记录与冻结版本复验](REVIEW.md)
