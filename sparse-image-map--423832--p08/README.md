# Sparse Image Map

Inspect the logical block layout of an Android sparse image on a workstation. A release engineer can trace a block back to bytes in the container, distinguish a repeated fill word from unspecified destination contents, and check stored CRCs before distributing the file. All addresses and chunk numbers start at zero. Intervals include the start and exclude the end.

## Try the included release image

Requires Python 3.9+ with its standard library. Tested with CPython 3.12.14 on Debian Linux. Run the following commands in this directory.

```sh
python3 sparsemap.py map examples/release.simg
python3 sparsemap.py locate examples/release.simg 2 --count 5 --json
python3 sparsemap.py read examples/release.simg 4097 9 | python3 -c 'import sys; print(sys.stdin.buffer.read().hex())'
python3 sparsemap.py verify examples/checked.simg --require-full
python3 -B -m unittest discover -s tests -v
```

The seven-block image starts with one RAW block. The next two blocks repeat the on-disk bytes `78 56 34 12`. Blocks 3–5 have no specified data, and block 6 starts at container byte 4176. Reading from byte 4097 lands one byte inside the first fill word and yields `563412785634127856`. The second image adds checks at logical blocks 3 and 7 and a header checksum of `f910ff8b`. [Recorded terminal session](evidence/demo.txt)

| Command | Result |
| --- | --- |
| `map IMAGE` | One header and one row per chunk. `file_header` identifies the chunk header. `file_payload` is the byte immediately after that header, and `payload_bytes` can be zero. |
| `locate IMAGE BLOCK --count N` | All chunks overlapping the requested logical blocks, their clipped intervals and the matching RAW source offset. Default count is one. |
| `read IMAGE BYTE_OFFSET LENGTH` | Requested bytes on standard output. A DONT_CARE intersection reports the undefined byte interval on standard error and exits 2 before emitting bytes. `--holes zero` explicitly synthesizes zeroes. |
| `verify IMAGE` | Computed logical CRC32, results at each stored checkpoint and the optional nonzero header checksum. `--require-full` requires a stored check covering the whole logical image. |

The three report commands accept `--json` for JSON Lines. The reader accepts decimal and `0x` offsets. Its default output limit is 16 MiB. Use `--max-bytes N` to request a larger interval deliberately. A zero-byte read at end-of-image is valid.

## Reading the result

- **DONT_CARE** describes bytes the image leaves unspecified. Their values after applying an image depend on the target storage and its writer. The Android CRC convention uses zeroes for those bytes. A zero-valued FILL is a specified write and has different semantics.
- **CRC32** stores a cumulative checksum through the current logical block boundary. It occupies zero logical blocks. An expected value of zero in a CRC32 chunk is still checked. A zero value in the header denotes an absent header checksum under the producer convention supported here.
- **Coverage** reports where checks were stored. `none` means only a checksum computed locally is available. `prefix` leaves a suffix outside the last stored check. `full` means a stored check reaches EOF. Inspect `mismatches` and the exit status for the comparison result. CRC32 detects accidental damage and has no authentication properties.
- **Exit codes** are 0 for a structurally valid successful request, 1 for a mismatch or unmet `--require-full`, and 2 for a format, bounds, input/output or invocation error. Report commands preflight all chunk metadata before emitting records. Binary reads also preflight hole policy. Consumers should check process status. Use stable, regular, seekable input files and capture new bytes in a separate destination.

## Cost and format coverage

The scanner walks little-endian sparse major version 1, skips declared extensions to both header types, and enforces block alignment, chunk sizes, cumulative block counts and the physical end of file. Each diagnostic for a malformed field includes its file byte offset. It accepts one standalone sparse container. Compressed wrappers, split-file assembly, ext4 filesystem objects and partition tables require separate tools.

Metadata scans seek past RAW payloads and retain one chunk at a time. A query uses linear time in chunk count with constant metadata memory. Byte reads and RAW CRC use buffers of at most 64 KiB. For large FILL and DONT_CARE runs, checksum verification doubles the length represented by a 32-bit polynomial operator, then selects lengths from the binary decomposition of the repeat count. Each run therefore takes logarithmic time in its logical length. Small runs use the host zlib implementation directly. [Native oracle results](evidence/oracles.txt) · [Recorded span timings](evidence/v3-large.txt)

## Why these checks exist

The Android release tools build a care map and explicitly clear selected neighboring blocks because dm-verity read-ahead can reach blocks left unspecified by an earlier write. A production bootloader also treats skip chunks differently from fills. Those two observed behaviors motivated the separate read policies and the range query. The intended benefit is avoiding a full expansion for a local investigation. [Source analysis and reference comparison](evidence/references.md)

## Reproduce

The bundled fixtures and test suite run offline. The optional original-producer check uses Android libsparse, simg2img and native zlib on a little-endian Linux host.

```sh
python3 examples/generate.py /tmp/regenerated.simg --expected-raw /tmp/sparsemap-expected.raw
cmp examples/release.simg /tmp/regenerated.simg
python3 examples/oracles.py
python3 examples/benchmark.py --blocks 268435457
```

`generate.py` defaults to `libsparse.so.0`. Pass `--library PATH` to select a different installed copy. `oracles.py` takes `--libsparse PATH` and finds `simg2img` on PATH. Native library dependencies must be in the loader's search path. The examples contain original deterministic byte patterns. No system partition or production firmware is included. [Fixture provenance and stages](evidence/iterations.md) · [Independent review](../_lab/batches/20261201-423832b170/reviews/P08-functional.md)
