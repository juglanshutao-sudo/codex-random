# Stage evidence

## V0 — isolate the receiving risk

Goal: distinguish scanned child identifiers from evidence of a packing operation. Examined the official 9.6.3 file and GS1 guideline Table 5-3. Ran `python3 evidence/probe.py /path/to/example_9.6.3-aggregation_event.jsonld` on the unmodified official download. The [raw result](v0.txt) records its SHA-256, the two observed serials and two class quantities. Accepting observed serials as initial ADDs would incorrectly produce two source-backed manifest entries. No customer or physical pallet was sampled.

## V1 — reconstruct, export and explain a shipment

Implemented the command-line replay engine, scoped JSON-LD reader, source journal, guarded tree and serialized CSV. Compared the five guided cutoffs to explicit per-serial lists in original and reversed input order. Ran the separate nested scenario against 15 hand-indexed serial-to-case relationships; every path had two matching source IDs. Verified exit codes and exports through the real command line. Read the generated CSV, nested tree and JSON, and reran the published example using its original file. Its journal has two observed serials and its manifest has zero rows.

Reproduction: run the README commands and `python3 -B -m unittest discover -s tests -v` from the project root. For the unmodified reference, supply the downloaded 9.6.3 document to the same CLI using its event timestamp and parent URI given in v0.txt. Project-authored fixtures and offline tests ship in this directory. Physical completeness, quantity reconciliation, JSON-LD expansion, error-declaration interpretation and independent review remain outside the V1 verification.

## V2 — independent review P10-1

Reproduced the dropped `/assets/00/part-A` using the reviewer's two-URI input on frozen V1. The [before result](v2-review-reproduction.txt) has one manifest row and a false unknown-container diagnostic. Changed the SSCC classifier to require HTTP(S), application identifier 00, 18 ASCII digits, and a correct GS1 modulo-10 check digit on Digital Link serial shipping container codes. Kept EPC SSCC URN handling. Private instance identifiers retain leaf eligibility when the SSCC pattern fails. Two new replay-level regression tests cover the exact review case, valid SSCC, bad digit, short value and original URN. The [V2 run](v2-tests.txt) passed all 17 cases; the two reviewer URLs each trace back to the packing event.

## V3 — evidence for changes between cutoffs

Added a second CLI and reused the same event-group reducer as single-cutoff replay. It loads each supplied document once and compares projected paths at each distinct in-range event time, including returns, temporary membership, hierarchy discovery and blocked intermediate states. Preserved the original snapshot and CSV entry points. Added an explicit input error for incorrect SSCC syntax/checksum on the public id.gs1.org resolver; ordinary private paths stay eligible as instances.

The independently hand-listed eight-serial oracle for `examples/repack-shift.jsonld` has five serialized leaves at each cutoff. Its six categories are two end-only, two start-only, one moved path, one return, one temporary and one unchanged. A case starts as a leaf and is later identified as a parent; its row contains zero changed removal edges. A nested clear test checks that unloading an ancestor is evidenced by that ancestor's edge. Reopening the CLI on an updated file set and supplying a freshly split, shuffled set both have regression coverage. A conflict can arise and be resolved inside the interval while both endpoints are valid; the comparison withholds rows and gives the first blocked time.

Run the two comparison commands below from this directory. The first prints the full change report. The second reruns all 27 tests. The [raw test transcript](v3-tests.txt), [CSV/JSON round-trip and compatibility check](v3-checks.txt) and [official sample interval result](v3-official-9.6.3.json) capture the final verification.

```sh
python3 -B compare.py examples/repack-shift.jsonld --pallet urn:epc:id:sscc:0614141.1234567890 --from 2024-01-02T08:00:00Z --to 2024-01-02T14:00:00Z
python3 -B -m unittest discover -s tests -v
```

The input remains event-time evidence. A simultaneous change with unknown order can block replay. The tool has no observations between event groups and offers no physical verification. The authored shift fixture supplements the published GS1 example. V3 has not been marked independently approved by the author.
