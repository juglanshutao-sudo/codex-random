# EpochWeave independent final review

**Pass.** The reviewed snapshot fixes the two V1 findings. Both replay clock encodings rejected a changed report before they emitted a CSV header. The source-backed explanation also retained ties on both sides of a gap.

Reviewer task `/root/file_release` · Project `20261201-b50fa832-P01` · Reviewed source `74cdc0425f5ed9cb0877caefc4da0ff6a91e7221`. Tests ran directly against the frozen snapshot on 2026-12-02 between 02:08 and 02:12 UTC, Linux x86_64, CPython 3.12.14 and pymseed 1.1.0. The independent V1 acceptance report supplies the original counterexample.

| Check | Decision and observed output |
|---|---|
| Full suite | Pass. `/tmp/ember-p01/venv/bin/python -B -m unittest discover -s tests -v` ran 16 tests in 6.322 s, all passed. This includes source-backed selection of 467 samples in observed BHZ record 4, with first and last amplitudes −500 and −222. |
| Original 10 Hz report drift | Pass. I used the original reviewer's near-boundary inventory, SHA-256 `9b268e97c4398310b6d4b05c7bd299a373072f9ba10b0e26c1ba51df71c22ca7`. Original-source replay emitted 97 rows for indices 3–99. Independently computed times and amplitudes agreed on every row. Sample 3 was `17040672003/10`. Changing only `records[0].rate_hz` to `"100"` exited 2 with empty stdout and `record rate_hz differs from waveform or requested ordinal`. |
| New blockette-100 edge | Pass. I extended the original big-endian record's blockette chain and stored 7.3 as binary32. Its actual rate is 7654605/1048576 Hz. The inventory gave decimal 7.3. All 97 selected times equalled 1704067200 plus the index divided by the actual binary32 rate. Changing the report to 100 Hz again exited 2 with zero output bytes. Input waveform SHA-256 `597405c1df96a028758fccc9fb8b0dd67dacf77cdc97e04e73705cdb7211ca96`. |
| Invalid tolerance | Pass. `audit fixtures/handover.xml fixtures/handover.mseed -o invalid --rate-ppm 1/0` exited 2 with an argparse message specifying a nonzero denominator. The requested output directory was absent. |
| V3 source-backed explanation | Pass. I inserted a duplicate of the third old-station channel and the first new-station channel into the demo inventory. For sample 36, `explain` returned both old candidates c3/c5 at exactly 1/10 s and both new candidates c1/c4 at exactly 2/5 s. The supplied suite also rejected a wrong original inventory and an altered response XPath before CSV output. Tied XML SHA-256 `56649d5c40ea0d3f08703523eabe4c514770ce0dd2c058a1cebe33764e0c3e80`. |

Run the following from the project snapshot with fresh output locations. The independent harness used `/tmp/file-release-20261202/P01/probe.py`. The new blockette starts at byte 56, with its binary32 rate at byte 60. All controls and altered data were outside the snapshot.

```sh
py=/tmp/ember-p01/venv/bin/python
"$py" -B epochweave.py audit /tmp/r-archives-b50/P01/rounding.xml fixtures/handover.mseed -o rounding
"$py" -B epochweave.py select rounding/intervals.json fixtures/handover.mseed --record 0 --slice 1 --inventory /tmp/r-archives-b50/P01/rounding.xml
"$py" -B epochweave.py audit fixtures/handover.xml fixtures/handover.mseed -o invalid --rate-ppm 1/0
```

No open finding from this review. The observed and constructed records establish replay behavior at file level. Observatory workflow and response calibration quality still require field assessment.

