# EpochWeave independent V1 acceptance

Reviewer task `/root/r_archives`, project `20261201-b50fa832-P01`. Examined snapshot `31626ce535c8cb23b953bfb920a5d3046d638c35`, entry point SHA-256 `7fe335ec0e8e2a93acb188606af9f3d7e616fb06dac892648be3d72080d3764a`. Tests ran 2026-12-01 18:52–18:55 UTC in a disposable copy, Linux x86_64, CPython 3.12.14, pymseed 1.1.0. I did not develop this project.

**Verdict.** Sample assignment, real-record selection and batch rollback passed. Selection from a report with an inconsistent sample rate silently emitted incorrect timestamps. Request a replay integrity fix and correction of the malformed tolerance error before final acceptance.

| Check | Observed result | Decision |
|---|---|---|
| Full suite | `/tmp/ember-p01/venv/bin/python -m unittest discover -s tests -v` printed `Ran 11 tests in 1.803s` and `OK`. | Pass |
| Observed BHZ and LHZ input | Auditing the two supplied ObsPy station/waveform pairs returned respectively five records / 2,400 unique samples and one record / 148 unique samples. Selected BHZ record 4, slice 0 held 467 samples. Its first and last values were −500 and −222. | Pass |
| New near-boundary case | Copied the first two BHZ epochs of the synthetic inventory, opened parent end dates, set the old channel end to 2024-01-01T00:00:00.299999999999999999999Z and the new start to the equivalent local-time spelling 2023-12-31T19:00:00.3-05:00. Only the new channel owned sample 3 of the 10 Hz ramp. All 97 selected amplitudes and all 97 rational times agreed with the independent index and clock formula. | Pass |
| Multi-file exception export | The same inventory audited both handover.mseed and anmo-bhz.mseed. It emitted six records. Counts were 100 unique and 2,400 missing for the unrelated observed channel. | Pass |
| Changed or truncated source | Flipping bit 0 at byte 100 of the ramp made selection exit 2 with `selected record SHA-256 differs from audit`. A good input followed by a file missing its last byte exited 2 with `Incomplete miniSEED record at end of stream, 1 more byte needed`. The requested batch output did not exist afterward. | Pass |

## Findings to retest

1. **Medium, replay time integrity.** After auditing the 10 Hz ramp, change only `records[0].rate_hz` in a copy of intervals.json from `"10"` to `"100"`. Run `select` against the original waveform. The authentic record hash still passes. In the near-boundary test the first selected row was `3,170406720003/100,3`, 270 ms early. The replay clock comes from the report in epochweave.py line 276, although the verified record already encodes it. A curator can silently publish incorrect sample times from an accidentally changed manifest. Derive rate from the verified header, check it against the report, and reject disagreement before writing the CSV header. Test both the fixed-header rational and blockette-100 paths.
2. **Low, invalid options.** Running `python epochweave.py audit fixtures/handover.xml fixtures/handover.mseed -o bad --rate-ppm 1/0` in the pinned environment ended with a traceback, `ZeroDivisionError: Fraction(1, 0)`, exit 1. A plain invalid word exits 2 correctly. Convert a zero denominator into an argparse usage error and exercise it through the CLI.

## Reproduction details

The work copy was `/tmp/r-archives-b50/P01`. Actual commands included the suite above and the following.

```sh
py=/tmp/ember-p01/venv/bin/python
"$py" epochweave.py audit fixtures/anmo-bh.xml fixtures/anmo-bhz.mseed -o anmo-bh
"$py" epochweave.py audit fixtures/anmo-lhz.xml fixtures/anmo-lhz-record.mseed -o anmo-lhz
"$py" epochweave.py select anmo-bh/intervals.json fixtures/anmo-bhz.mseed --record 4 --slice 0
"$py" /tmp/r-archives-b50/p01-review.py
```

The last harness retained the first station, removed its sibling, cloned the station's first channel, applied the two new dates and removed the new channel's end. It ran `audit rounding.xml fixtures/handover.mseed fixtures/anmo-bhz.mseed -o rounding`. Raw output was `{"by_status": {"missing": 2400, "unique": 100}, "records": 6, "samples": 2500}`. The half-open ranges were `[(0,3,n1.s1.c1),(3,100,n1.s1.c2)]`. The generated XML, intervals.json and exceptions.csv hashes were respectively `9b268e97c4398310b6d4b05c7bd299a373072f9ba10b0e26c1ba51df71c22ca7`, `ae300a7d742d56f5bee9f3841bab5c182a063e67e29000b6f2f5769d5428870c` and `df0bc0dd3cdcb78720b3873f7c4bd532453acf9cce1c72bde4ca9f9c685a1066`.

The near-boundary input is reviewer-generated. The two supplied Albuquerque pairs cover field waveforms. Calibration quality and use in a production observatory remain outside this acceptance run.
