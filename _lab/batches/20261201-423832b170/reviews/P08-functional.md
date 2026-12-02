# P08 independent functional review

Reviewer P07, separate agent from P08's author. Tested the frozen V1 tree `10ff7b47635718839600e6457be233d58b591320` in the shared Linux workspace, invoking its Python CLI and inspecting its parser, sparse range reader, and cumulative CRC checker. No project source edits.

## Confirmed on V1

- All seven distributed tests passed. Reviewed how the four-chunk AOSP fixture stores raw bytes, a four-byte little-endian fill, a three-block undefined range, and a final raw block.
- `read examples/release.simg 0 28672 --holes zero` returned 28,672 bytes. Independent hashlib and zlib checks gave SHA-256 `d1b05e1f87162da6c6c30b1104efe4ed871e109e22814ddee3299982a0aba28c` and CRC32 `f910ff8b`. Crossing from the preceding fill into the hole with offset 12287 and length 2 returned exit 2 and zero bytes on stdout.
- `verify examples/checked.simg --require-full --json` matched both checkpoint records and the header check. End coverage was full. This exercises the defined zero-view checksum while reads preserve undefined-hole semantics by default.

## Findings sent to P08

1. Integrity failure can produce a normal-looking, complete map. Append ASCII X to release.simg, run map and locate block 0. Both exit 2 with “1 trailing bytes” at 0x2050. Map had already emitted five normal records. Locate had emitted its one matching record. Consumers using streaming rows can act on an invalid container. Preflight structural validity before reporting rows or require an unambiguous validation boundary. Binary read already emits zero bytes on the same input.
2. Verification of compressed holes processes the expanded length. Pack a little-endian sparse 1.0 header with fields `(0xed26ff3a,1,0,28,12,4096,268435456,1,0)` and one `(0xcac3,0,268435456,12)` chunk. The resulting 40-byte, 1-TiB image exceeded a one-second smoke-test timeout for `verify --require-full --json`. Source confirms a 64-KiB loop across the logical length even when there is no stored check. Repeated-byte CRC advancement would preserve the zero-view digest without full expansion.

V2/final independent recheck pending.

## Independent final recheck

Against final runtime SHA-256 `a6cbb4bdff803353d21a9d6c48da87cef88b40f9200d6df90fc08af3b47a3f10` (sparsemap.py) and `911295e4f152ad5b3cabfe1c87501d4a0d4a0af9cee2a47bac3a9e80506d6d96` (repeated_crc.py), all 13 author tests passed. The same independent AOSP-fixture, cross-hole and full-coverage checks reproduced their V1 digest and expected outcomes. The trailing-byte mutations returned exit 2 and zero stdout for map, locate and read. The same 40-byte container with 1 TiB of DONT_CARE returned the correct missing-coverage exit 1, zero mismatches and CRC32 `0d968558` in 0.045 seconds including CLI startup. As a separate checksum oracle I computed the 64 KiB zero-page CRC with Python zlib and repeatedly combined equal-length pages with the system libz's `crc32_combine64` until reaching 1 TiB. The value matched. Both findings are closed on these hashes.
