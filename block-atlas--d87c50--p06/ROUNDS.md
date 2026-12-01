# Development record

V0 establishes bounded member decoding and boundary reconstruction. The original fixture inflates to twelve bytes through Python gzip; the independently expected data boundaries are (32,4) and (63,7). The mechanism tests cover CRC, ISIZE, BSIZE disagreement, a missing or truncated EOF, additional fields, ordinary gzip, and an oversized inflated block. Run `python3 -B -m unittest -v`. The batch lead snapshots each reported stage.

V1 adds the end-to-end index, verify and slice commands, output staging and strict range handling. `evidence/v1-tests.txt` records the CLI tests plus every one of the 91 possible intervals for each terminal index convention. `evidence/v1-interop.json` records actual bgzip 1.21 cross-reads using each program's sidecar on two streams. One crosses two boundaries in the tiny hand fixture and the other spans multiple blocks in a bgzip-produced binary file.
