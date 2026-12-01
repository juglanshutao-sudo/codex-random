# Block Atlas

Recover a missing binary .gzi index and extract exact byte ranges from a local BGZF archive. Python 3.10 or newer with zlib is the only runtime dependency. The command accepts generic bytes such as text logs, binary records, and compressed catalogs.

```sh
python3 block_atlas.py index fixtures/three.bgz -i /tmp/three.gzi
python3 block_atlas.py verify fixtures/three.bgz -i /tmp/three.gzi
python3 block_atlas.py slice fixtures/three.bgz 3 6 -i /tmp/three.gzi
```

The last command writes the six bytes `dEFGhi` to stdout. Offset 7 and length 2 yield `hi`. Offset 12 and length 0 yield empty output. Use `-o slice.bin` for a binary file. Omitting `-i` uses the path of the archive with `.gzi` appended. Indexing and file extraction replace the destination only after success. Diagnostics go to stderr. An invalid or incomplete range exits with status 1. stdout extraction stages output in temporary storage so a damaged later member or oversize request produces no partial bytes.

## Integrity and coordinates

`index` checks all headers, extra-field boundaries, compressed block lengths, DEFLATE boundaries, uncompressed sizes and CRC32 values. This version requires a final 28-byte canonical EOF marker. The 8-byte little-endian count precedes 16-byte pairs containing the compressed address followed by the cumulative uncompressed address. The first block has implicit address (0,0). New indexes omit a terminal record. Verification accepts an optional final pair for the EOF marker.

`slice` accepts an absolute zero-based uncompressed offset and a nonnegative length. It parses sidecar records, chooses the last boundary at or before the start, and inflates the selected members. The source is seekable. A slice checks the canonical marker and integrity of the members it reads. Use `verify` when pairing an existing archive and index for the first time. A structurally valid .gzi has no embedded checksum or file identity. The full check reconstructs every boundary against the supplied archive. An invalid range, missing EOF or damaged sidecar returns a nonzero exit.

## Reproduce the checks

```sh
python3 -B fixtures/make.py
python3 -B -m unittest -v
python3 -B compare_bgzip.py
```

The optional last command requires HTSlib bgzip in PATH. It tests both directions of compatibility on the three-block example and an independently compressed 281,600-byte binary ramp. The example archive, canonical index, extracted bytes, corrupt samples and fixture writer live in [fixtures](fixtures). The recorded runs include exact software versions, index sizes and slice hashes. [Interop run](evidence/v1-interop.json) · [Stage record](ROUNDS.md) · [Design and comparisons](DESIGN.md)

The source, fixtures, and sample contents were authored for this project. The comparison uses a separately installed HTSlib executable under its upstream licensing terms. It is not bundled. No additional redistribution license is asserted here. [HTSlib license](https://github.com/samtools/htslib/blob/1.21/LICENSE)
