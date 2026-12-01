## V0 · Sample-grid and record-decoder spike

The first run tested whether a half-open output slice could preserve both inclusive metadata endpoints, with no samples lost, using a shared endpoint both on and off the grid. The initial implementation projected each epoch through ceil(start × rate) and floor(end × rate) + 1. At 10 Hz the 2.35 s boundary produced lengths 24 and 76. The 2.30 s boundary preserved one doubly claimed sample. At 20/3 Hz the same singleton occurred exactly at 0.45 s. Record-level libmseed decoding also exposed five distinct records for the BHZ minute, including sub-100-microsecond start corrections. See [raw output](evidence/v0.txt).

The probe only counted claims. It could not identify a response, explain a conflict, limit a reused station code to its parent epoch, or distinguish a shared boundary from a true overlap. These became acceptance criteria for V1.

## V1 · Record-to-response audit

Added ancestry-clipped StationXML indexing, stable response locators, an event sweep, single-sample conflict classification, replayable compressed-record offsets, and a SHA-verified sample selector. Outputs include CSV/JSON and a dedicated exception table. A seeded differential oracle compares discrete membership against 240 generated rational grids. Pipeline tests exercise real STEIM2 fixtures, both header byte orders, original header correction flags, duplicate-time physical records, parent clipping, malformed/truncated inputs, and actual selection. All 11 tests passed in the clean environment. [Test output](evidence/v1-tests.txt) · [CLI run](evidence/v1-cli.txt)

The real BHZ minute used one response across five physical records. A switch and deliberate ambiguities were introduced only in the separate invented example. Remaining field questions include operator preference at adjacent endpoints and whether manifest-based selection fits an existing processing pipeline.

## V2 · Replay timing and invalid-tolerance corrections

The independent V1 reviewer changed only the report rate of an authentic 10 Hz record and obtained a plausible, incorrect timestamp. The owner reproduced the failure at sample 11, which replayed at 0.11 s instead of 1.1 s after the physical start. A second reproduction produced a Python traceback and exit 1 for a tolerance of 1/0. Three new regression tests failed against the V1 entry point before implementation. [Independent reproduction](reviews/acceptance.md)

Audit and replay now derive the rational clock from the same header decoder. Replay compares the record ordinal, NSLC, start time, length, count, rate source and rate with the physical record, then reconstructs the interval partition from parent/child bounds and the authenticated waveform clock before emitting CSV. Rate tolerances with zero denominators or negative values produce exit 2. Owner tests include deliberate field edits, a little-endian blockette-100 clock, a 20/3 Hz factor/multiplier clock, and a valid handover at a time-zone-equivalent endpoint. All 14 tests passed. [Raw test output](evidence/v2-tests.txt) · [CLI recheck](evidence/v2-cli.txt)

## V3 · Source-backed sample explanation

Added a curator-facing `explain` command and source-backed selection with `--inventory`. A trace-gap finder can identify missing waveform data and the StationXML Validator can identify an invalid parent/child interval. Neither reference returns the original hierarchy date that excludes a particular observed sample. This implementation verifies the original XML digest and the target channel's catalog, recomputes sample coverage against the supplied XML, and produces an evidence record for one physical sample. For a gap, a curator can inspect both nearest epochs, tied alternatives, exact temporal distances, and the dates that limit each epoch.

The synthetic sample 36 is 0.1 s past the first parent station's closing date and 0.4 s before the next station opens. Sample 20 retains both shared-endpoint candidates. On real BHZ record 4, source-backed replay returned 467 samples with endpoints −500 and −222. Altering just a manifest response XPath or supplying a different XML rejected export before the CSV header. All 16 owner tests passed. [Gap explanation](evidence/v3-gap.json) · [Test output](evidence/v3-tests.txt)

Source-backed checks require access to the original XML. Response calibration quality, deployment in an observatory, and large-manifest replay memory use remain outside this verification.
