# EpochWeave

Audit which instrument response applies to **each sample of a miniSEED 2 record**. EpochWeave matches the network, station, location and channel, intersects the three levels of StationXML dates, and produces slices a waveform curator can select by file offset and sample index. A handover exactly on a sample is queued for review. The same handover between samples produces two ready-to-use selections.

## Run the tutorial

Requires Python 3.10+ and the pinned EarthScope pymseed library with its libmseed backend. The tutorial uses local fixtures and needs an internet connection only for the initial package installation. Run from this directory in a POSIX shell.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt

python epochweave.py audit fixtures/handover.xml fixtures/handover.mseed -o tutorial
cat tutorial/exceptions.csv
python epochweave.py explain tutorial/intervals.json fixtures/handover.mseed \
  fixtures/handover.xml --record 0 --sample 36
python epochweave.py select tutorial/intervals.json fixtures/handover.mseed \
  --record 0 --slice 1 > chosen.csv
cat chosen.csv

python epochweave.py audit fixtures/anmo-bh.xml fixtures/anmo-bhz.mseed -o anmo
python epochweave.py select anmo/intervals.json fixtures/anmo-bhz.mseed \
  --record 0 --slice 0 --inventory fixtures/anmo-bh.xml > observed.csv
python epochweave.py audit fixtures/anmo-lhz.xml fixtures/anmo-lhz-record.mseed -o lhz
python -m unittest discover -s tests -v
```

Each audit needs a new output directory. One inventory can cover several waveform files placed before `-o`. A failed input prevents publication of the batch. A successful audit returns exit code 0, including when it finds exceptions. Operational or input errors return 2.

In the invented 10 Hz tutorial, the first instrument ends 1.03 seconds after recording starts. The next one owns samples 11 through 19. Sample 20 falls exactly on a shared endpoint. The 0.2-second interior overlap covers samples 30 through 32. The original station epoch clips a channel with an open end at sample 35. After a relocation, samples 40–47 have a matching channel with no response. The two observed Albuquerque examples cover 2,400 samples across five 40 Hz records and 148 samples in one 1 Hz record. [Fixture provenance](fixtures/SOURCES.md)

## Read the audit

| Output | Contents |
|---|---|
| intervals.csv | One slice per row. Record ordinal, byte offset and length, half-open indices, first and last sample time, interval class, reason and candidate keys. |
| exceptions.csv | Every interval that needs human review, with the same columns. |
| intervals.json | Grouped physical records and slices, counts by status, both waveform-record and inventory SHA-256, and an epoch dictionary. Each candidate gives its three original date pairs, effective bounds and namespace-qualified XPath into the audited XML. |

`start_index` is inclusive and `stop_index` is exclusive. Use the range directly as a Python slice of the decoded physical record. Record and slice ordinals begin at zero. The final sample time in the report is inclusive. Rational Unix seconds and rates are encoded as strings and can be parsed by Python's `fractions.Fraction`. XPath prefixes are defined in `xpath_ns`. For instance, the real BHZ record selects `n1.s1.c9`, the ninth channel beneath the first network and station. The `select` command verifies the supplied record's digest and decodes its stored amplitudes to CSV. It accepts unique slices and leaves all calibration decisions to the caller.

| Status | Condition |
|---|---|
| unique | One effective channel has a response and its rate agrees within tolerance. |
| missing | The sample has no effective channel, or its sole candidate lacks response content. The reason distinguishes the cases. |
| boundary_review | Multiple epochs meet at the exact sample. Their effective bounds touch there and do not share interior time. |
| ambiguous | Multiple epochs overlap. Even a nonzero overlap containing only one sampled instant belongs here. |
| rate_mismatch | The sole response declares a conflicting sample rate. |
| rate_unknown | The sole response has no declared sample rate. |

### Trace one decision to its source

Run `explain` with the original StationXML and the zero-based record and sample index. For tutorial sample 36, the previous channel's own end is open. Its parent station closes 0.1 seconds before the sample and the next station opens 0.4 seconds after it. The JSON gives source and record hashes, exact distances, each original date, the hierarchy level that limits the start and end, and response XPaths. Tied nearest epochs are all returned. For sample 20 it instead shows the two candidates that touch on the 10 Hz clock. [Recorded gap explanation](evidence/v3-gap.json)

Replay always checks the physical record digest and header identity, derives the sample times from the physical clock, and reconstructs the slices against the manifest's epoch catalog. Add `--inventory ORIGINAL.xml` to `select` to check the inventory digest, target-channel catalog and response paths against your source file. `explain` always uses both source files. These checks establish consistency with the inputs you supply. Keep the input files and tolerance with a report that will be used later. Replay currently reads the full JSON manifest into memory.

### Time policy

Metadata bounds are closed. A missing bound is open in that direction. For a record starting at time t with rate r and N samples, an effective epoch [a,b] projects to the sample interval [ceil((a−t)r), floor((b−t)r)+1), clipped to [0,N). A sweep over these endpoints tracks the actual candidate identities. A multi-candidate status takes priority over response presence and rate. Empty intersections between different hierarchy levels are recorded in the epoch catalog and cannot claim samples.

libmseed reads physical record boundaries and corrected UTC start times. The fixed-header SEED factor/multiplier is retained as an exact rational clock. A blockette 100 rate overrides it using the exact stored binary32 value. StationXML SampleRateRatio takes precedence over its decimal SampleRate. The default allowed metadata discrepancy is one part per million relative to the waveform rate. For exact equality add `--rate-ppm 0`. Changing tolerance only changes the agreement decision. Samples always use the waveform clock.

### Scope and limits

This is a coverage audit for regular numeric miniSEED 2 waveform records with positive sample counts/rates. Each record retains a separate identity, including overlapping or duplicate records on disk. Header-only audit scales with epoch transitions within the record. Waveform decompression occurs during selection. The report stores SHA-256 per record for later replay. A StationXML Response must contain a stage, sensitivity or polynomial. Scientific response coefficients, orientation, processing history and XML schema validity require separate review. A rate ratio is treated as authoritative when both XML rate fields exist. Legacy station timestamps without a time-zone suffix are interpreted as UTC. Leap-second timestamps and records flagged for an inserted or deleted leap second require external handling. The audit uses POSIX time and assumes other input clocks already use that scale.

## Why this workflow exists

In a 2024 metadata test, AdriaArray and ORFEUS contributors reported overlapping channel epochs in EIDA station files downloaded on June 7, including IV.CPIS..HHE. A separate ObsPy discussion describes reused station codes after relocations and ambiguous choices in a historical inventory. These reports establish a metadata problem. Adoption of a per-record selection manifest and a closed-boundary review policy still needs field validation. [EIDA issue 167](https://github.com/EIDA/userfeedback/issues/167) · [ObsPy user discussion](https://discourse.obspy.org/t/get-response-neglecting-station-start-enddate-in-inventory/830)

| Existing tool | Where its result fits |
|---|---|
| ObsPy Stream.get_gaps | Compares trace endpoints and reports gap or overlap sizes. An uninterrupted trace can still span an internal instrument change. [ObsPy documentation](https://docs.obspy.org/packages/autogen/obspy.core.stream.Stream.get_gaps.html) |
| IRIS StationXML Validator | Defines inclusive epochs and checks sibling overlap and parent containment (rules 111, 112, 211 and 212). The audit adds observed sample coordinates to these metadata questions. [Validation rules](https://iris-edu.github.io/stationxml-validator/tests.html) |
| EarthScope mseedindex | Catalogs identifiers, times and byte locations in JSON or databases. EpochWeave reads those waveform files and resolves per-sample response candidates. [mseedindex](https://github.com/EarthScope/mseedindex) |

[StationXML field reference](https://docs.fdsn.org/projects/stationxml/en/latest/reference.html) · [pymseed](https://github.com/EarthScope/pymseed) · [Iteration record](ITERATIONS.md) · [Recorded example](evidence/handover/intervals.csv)
