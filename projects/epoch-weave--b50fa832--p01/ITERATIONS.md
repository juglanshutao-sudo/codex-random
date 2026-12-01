## V0 · Sample-grid and record-decoder spike

The first run tested whether a half-open output slice could preserve both inclusive metadata endpoints, with no samples lost, using a shared endpoint both on and off the grid. The initial implementation projected each epoch through ceil(start × rate) and floor(end × rate) + 1. At 10 Hz the 2.35 s boundary produced lengths 24 and 76. The 2.30 s boundary preserved one doubly claimed sample. At 20/3 Hz the same singleton occurred exactly at 0.45 s. Record-level libmseed decoding also exposed five distinct records for the BHZ minute, including sub-100-microsecond start corrections. See [raw output](evidence/v0.txt).

The probe only counted claims. It could not identify a response, explain a conflict, limit a reused station code to its parent epoch, or distinguish a shared boundary from a true overlap. These became acceptance criteria for V1.

## V1 · Record-to-response audit

Added ancestry-clipped StationXML indexing, stable response locators, an event sweep, single-sample conflict classification, replayable compressed-record offsets, and a SHA-verified sample selector. Outputs include CSV/JSON and a dedicated exception table. A seeded differential oracle compares discrete membership against 240 generated rational grids. Pipeline tests exercise real STEIM2 fixtures, both header byte orders, original header correction flags, duplicate-time physical records, parent clipping, malformed/truncated inputs, and actual selection. All 11 tests passed in the clean environment. [Test output](evidence/v1-tests.txt) · [CLI run](evidence/v1-cli.txt)

The real BHZ minute used one response across five physical records. A switch and deliberate ambiguities were introduced only in the separate invented example. Remaining field questions include operator preference at adjacent endpoints and whether manifest-based selection fits an existing processing pipeline.
