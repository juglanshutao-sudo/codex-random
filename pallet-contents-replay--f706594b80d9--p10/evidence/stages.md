# Stage evidence

## V0 — isolate the receiving risk

Goal: distinguish scanned child identifiers from evidence of a packing operation. Examined the official 9.6.3 file and GS1 guideline Table 5-3. Ran `python3 evidence/probe.py /path/to/example_9.6.3-aggregation_event.jsonld` on the unmodified official download. The [raw result](v0.txt) records its SHA-256, the two observed serials and two class quantities. Accepting observed serials as initial ADDs would incorrectly produce two source-backed manifest entries. No customer or physical pallet was sampled.

## V1 — reconstruct, export and explain a shipment

Implemented the command-line replay engine, scoped JSON-LD reader, source journal, guarded tree and serialized CSV. Compared the five guided cutoffs to explicit per-serial lists in original and reversed input order. Ran the separate nested scenario against 15 hand-indexed serial-to-case relationships; every path had two matching source IDs. Verified exit codes and exports through the real command line. Read the generated CSV, nested tree and JSON, and reran the published example using its original file. Its journal has two observed serials and its manifest has zero rows.

Reproduction: run the README commands and `python3 -B -m unittest discover -s tests -v` from the project root. For the unmodified reference, supply the downloaded 9.6.3 document to the same CLI using its event timestamp and parent URI given in v0.txt. Project-authored fixtures and offline tests ship in this directory. Physical completeness, quantity reconciliation, JSON-LD expansion, error-declaration interpretation and independent review remain outside the V1 verification.
