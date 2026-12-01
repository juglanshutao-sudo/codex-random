# Block Atlas

Recover a missing binary .gzi index and extract exact byte ranges from a local BGZF archive. Python 3.10 or newer with zlib is the only runtime dependency. The command accepts generic bytes such as text logs, binary records, and compressed catalogs.

```sh
python3 block_atlas.py index fixtures/three.bgz -i /tmp/three.gzi
python3 block_atlas.py verify fixtures/three.bgz -i /tmp/three.gzi
python3 block_atlas.py slice fixtures/three.bgz 3 6 -i /tmp/three.gzi
```

The last command writes the six bytes `dEFGhi` to stdout. Offset 7 and length 2 yield `hi`. Offset 12 and length 0 yield empty output. Use `-o slice.bin` for a binary file. Omitting `-i` uses the path of the archive with `.gzi` appended. Indexing and file extraction replace the destination only after success. Diagnostics go to stderr. An invalid or incomplete range exits with status 1. stdout extraction stages output in temporary storage so a damaged later member or oversize request produces no partial bytes.

## Integrity and coordinates

`index` checks all headers, extra-field boundaries, compressed block lengths, DEFLATE boundaries, uncompressed sizes and CRC32 values. The final 28-byte canonical EOF marker is required. Appended streams may contain interior empty members. These consume compressed space and undergo the same integrity checks as data blocks. The 8-byte little-endian count precedes 16-byte pairs containing the compressed address followed by the cumulative uncompressed address. The first block has implicit address (0,0). New indexes omit a terminal record. Verification accepts an optional final pair for the EOF marker.

`slice` accepts an absolute zero-based uncompressed offset and a nonnegative length. It parses sidecar records, chooses the last boundary at or before the start, and inflates the selected members. The source is seekable. A slice checks the canonical marker and integrity of the members it reads. Use `verify` when pairing an existing archive and index for the first time. A structurally valid .gzi has no embedded checksum or file identity. The full check reconstructs every boundary against the supplied archive. An invalid range, missing EOF or damaged sidecar returns a nonzero exit.

## Repeated range reads

Append `--also OFFSET LENGTH` for each additional range. The output concatenates the exact bytes of all requests, in command order. For example, the following produces `hidEFGhi`. A failure anywhere discards the staged output.

```sh
python3 block_atlas.py slice fixtures/three.bgz 7 2 --also 3 6 --also 12 0
```

In Python, construct `RangeReader(archive_stream, index_stream)` on open binary files and call `reader.extract(offset, length, output_stream)` repeatedly. Keep the archive and sidecar stable while the reader is active. Each reader holds structurally checked index entries and one decoded data block in memory. Direct Python calls stream bytes to the caller's output and may have written a prefix if a later block fails.

On a workload of 256 queries in 64 randomly located groups across 8,192 blocks, V1 read 33,552,384 index bytes and 28,005 archive bytes. The reusable reader read 131,064 index bytes and 8,364 archive bytes. Every result matched the original two-mebibyte byte string. The counts measure bytes delivered to Python by file reads. Filesystem caching and device I/O were not measured. Run `python3 -B measure_seeks.py` to reproduce both single-request and repeated-request costs. [Recorded workload](evidence/v3-io.json) · [Per-query counts](evidence/v3-queries.tsv)

## Reproduce the checks

```sh
python3 -B fixtures/make.py
python3 -B -m unittest -v
python3 -B compare_bgzip.py
```

The optional last command requires HTSlib bgzip in PATH. It tests both directions of compatibility on the three-block example, a joined pair with an interior EOF, and an independently compressed 281,600-byte binary ramp. The example archive, canonical index, extracted bytes, corrupt samples and fixture writer live in [fixtures](fixtures). The recorded runs include exact software versions, index sizes and slice hashes. [Interop run](evidence/v2-interop.json) · [Stage record](ROUNDS.md) · [Design and comparisons](DESIGN.md)

The source, fixtures, and sample contents were authored for this project. The comparison uses a separately installed HTSlib executable under its upstream licensing terms. It is not bundled. No additional redistribution license is asserted here. [HTSlib license](https://github.com/samtools/htslib/blob/1.21/LICENSE)
