# PPF1 interchange format

One file contains exactly one binary frame. Integers use unsigned big-endian representation.

| Offset | Bytes | Meaning |
|---:|---:|---|
| 0 | 4 | ASCII PPF1 |
| 4 | 1 | maximum code width, 1 through 255 |
| 5 | 2 | count of symbol entries n, 0 through 256 |
| 7 | 8 | number of decoded bytes |
| 15 | 8 | number of meaningful payload bits B |
| 23 | 4 | IEEE CRC-32 of decoded bytes, as returned by Python zlib.crc32 |
| 27 | 2n | ascending (byte, width) unsigned octet pairs |
| 27 + 2n | ceil(B/8) | packed payload |

Every table byte is unique and every length lies in [1, cap]. A multi-symbol table fills Kraft capacity exactly. The only singleton code is 0, of width one. An empty table requires an empty message. An empty message may still carry its training table. The CRC-32 of the empty message is zero.

Visit the table by increasing width then increasing symbol value. Starting at integer zero, left shift the next-code cursor by the difference between the new and previous width, assign the result, then increment the cursor. A valid assignment always fits its width. Emit each symbol’s code most-significant bit first and fill each payload byte from bit 7 to bit 0. The final unused low bits must be zero. Read exactly B bits, stop on a codeword boundary and verify the decoded length and CRC-32. Extra bytes are invalid. The CRC covers decoded content only and is a corruption check. Changes to metadata can describe the same decoded message.

For example, an alphabet with 41→0, 42→10 and 43→11 encodes the bytes 41 42 43 as five bits 01011. Three zero padding bits give payload byte 58 (hex).
