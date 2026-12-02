# Development and verification record

| Stage | Question and actual change | Result |
| --- | --- | --- |
| V0 | Could a real AOSP producer preserve the distinction between a skipped region and a specified fill? Built a deterministic seven-block image with the native writer. Decoded it using an independent command-line tool. | The companion dumper found RAW/FILL/DONT_CARE/RAW. `simg2img` yielded all 28,672 expected bytes. [Offsets and matching SHA-256](v0.txt) |
| V1 | Implemented streaming metadata interpretation, range resolution, byte extraction and cumulative CRC comparison. Added a second fixture with a prefix checkpoint, full checkpoint and header checksum. | Seven tests passed. The three stored CRCs matched. Verifying a 44-byte file representing 4 GiB took 1.2343 s on this run because the CRC loop visited every logical byte. [Checks](v1.txt) · [Timing](v1-large.txt) |
| V2 | Independent review of the frozen V1 version revealed a trailing byte could cause a report to fail after it emitted valid-looking rows. Added structural preflight for text and JSON output, including verify. | Regression tests require empty stdout and exit 2 for corrupt-trailer map, locate and verify operations. Eight tests passed. [Test output](v2-tests.txt) |
| V3 | Replaced repeated-buffer hashing of large constant runs with polynomial doubling. Added a >1 TiB CLI case, prefix-only/zero-CRC checks, seeded comparisons on both sides of the fast-path threshold and native C oracles. | Thirteen tests passed. The same 4 GiB CRC took 0.0380 s. A 1 TiB plus one block FILL took 0.0362 s. Native libsparse accepted the checked fixture and rejected a one-byte modification. [Tests](v3-tests.txt) · [Timings](v3-large.txt) · [Native checks](oracles.txt) |

Timings are individual wall-clock observations, including CLI startup, on the shared Linux runner with Python 3.12.14. They vary with machine load. Reproduce them using `python3 examples/benchmark.py` and `python3 examples/benchmark.py --blocks 268435457`. The first command constructs 4 GiB logically. The second constructs 1 TiB plus 4096 bytes. Each temporary sparse file occupies 44 payload-and-header bytes.

## Fixture lineage

`release.simg` was emitted by the AOSP C API in `examples/generate.py`. It has SHA-256 `5a8e0949595a39839af60ee00056442b5349919d8f5e81c83ff1b63f21e25e9c`. The two RAW records use distinct deterministic byte sequences, and logical blocks 1 and 2 repeat 0x12345678 in little-endian byte order. The unwritten region makes libsparse emit DONT_CARE. All source bytes are original.

`checked.simg` is a derived fixture. `python3 examples/add_checks.py` reads the known original, inserts a 16-byte prefix CRC record, appends a full CRC record and writes the final checksum into the header. Both CRC values come from standard zlib over the independently constructed logical contents. The native AOSP reader accepted this derived container with CRC checking enabled. Its native negative control changes one RAW byte while preserving the stored CRCs.
