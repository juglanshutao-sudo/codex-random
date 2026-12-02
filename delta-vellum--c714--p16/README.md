# 差分书页 · Delta Vellum

Build a portable binary patch between two local revisions, see which bytes were reused, and check the reconstructed file before publishing it. For version-storage learners, the demo changes a 16-page instrument calibration file by moving three pages, dropping one and inserting a calibration note. It works with arbitrary byte content.

## Try the checked-in patch

From this directory, with Python 3.10+ (standard library) and a POSIX shell:

```sh
python3 delta_vellum.py inspect demo/update.vlm
python3 delta_vellum.py verify demo/baseline.bin demo/update.vlm
python3 delta_vellum.py apply demo/baseline.bin demo/update.vlm rebuilt.bin
cmp demo/revision.bin rebuilt.bin
```

The sample patch occupies 130 bytes for a 3,863-byte target. Three COPYs cover 3,841 bytes and one ADD supplies 22 bytes. Inspect checks the structure and reports declared hashes. Verify and apply also hash the supplied base and reconstructed bytes. A valid SHA-256 comparison detects mismatched content. The producer's identity requires a separate trusted channel.

## Make and reverse a patch

```sh
python3 delta_vellum.py make demo/baseline.bin demo/revision.bin forward.vlm
python3 delta_vellum.py invert demo/baseline.bin forward.vlm rollback.vlm
python3 delta_vellum.py apply demo/revision.bin rollback.vlm restored.bin
cmp demo/baseline.bin restored.bin
python3 -B -m unittest discover -s tests -v
```

Invert verifies the forward patch, reconstructs its target in memory, and generates a verified reverse delta against that target. Deleted material comes from the supplied original base.

Make rebuilds its own patch and checks both hashes before writing it. Each output must be distinct from all inputs. Successful writes replace an existing destination by same-directory rename after flushing and synchronizing a temporary file. File contents are the unit of reconstruction. Output permissions come from the fresh temporary file. Errors return code 2 and diagnostics on stderr. Run commands with distinct destination paths when independent concurrent results must be preserved.

## Trace a byte range

```sh
python3 delta_vellum.py inspect demo/update.vlm --range 14 34
```

In this half-open range, target bytes 14–21 come from literal data at patch offset 95. Bytes 22–33 come from the base at offset 1,535. The note's final byte happens to equal the byte preceding a moved page, so the encoder can reuse both in one COPY. The listing intersects each instruction with the requested range and returns the first 64 intersections with an omitted count. Narrow the range to inspect later intersections.

## Matching and limits

The encoder indexes 32-byte anchors in the base and rolls a two-sum checksum over target windows, including unaligned windows after an insertion. On checksum hits, it compares the actual bytes and chooses the longest forward match among at most four retained offsets. Before emitting a COPY, it extends backward over matching pending literals as far as the preceding COPY or the source start. Each successful comparison advances beyond the selected forward match. The index samples at most 32,768 source offsets. This bounds auxiliary index size and gives linear scan work with a fixed width and candidate cap. Sampling and the four-offset cap can miss matches. Files without matching anchors encode as literals and can grow by the header and instruction overhead.

The codec holds each revision in memory and accepts up to 16 MiB per revision. It reads binary file contents without applying names, modes, links or timestamps. Format details and hand-decoding instructions appear in [the VLM1 reference](docs/format.md). The checked-in fixtures and [evidence](docs/iterations.md) can be reproduced locally. Reference comparisons appear in [sources](docs/sources.md).

[独立审查、反例与复验记录](docs/independent-review/README.md)
