# VLM1 wire reference

Offsets count from zero. All 32-bit integers are unsigned big-endian. The header contains four ASCII bytes `VLM1`, source length, target length, 32 raw SHA-256 bytes for the source, then 32 for the target. It occupies 76 bytes.

Starting at byte 76, read one ASCII opcode at a time in output order.

| Opcode | Payload | Output |
| --- | --- | --- |
| C (0x43) | source offset (4 bytes), length (4 bytes) | source[offset:offset+length] |
| A (0x41) | length (4 bytes), literal data (length bytes) | literal data |

Every length is positive. Every copy must fit the original source. Stop when output reaches the declared target length and require exact end of patch. The empty target uses a header with no instructions. Validate the source size and SHA-256 before reconstruction and the target SHA-256 before publication. Implementations here accept source and target sizes up to 16 MiB, patches up to 16 MiB + 81 bytes and at most 1,048,577 instructions.

For source bytes 00–7f and target ASCII XYZ followed by source bytes 20–5f, the body is `41 00000003 58595a 43 00000020 00000040` (hex). This single ADD followed by one COPY is an independent golden-vector test.
