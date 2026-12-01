# Development record

V0 establishes bounded member decoding and boundary reconstruction. The original fixture inflates to twelve bytes through Python gzip; the independently expected data boundaries are (32,4) and (63,7). The mechanism tests cover CRC, ISIZE, BSIZE disagreement, a missing or truncated EOF, additional fields, ordinary gzip, and an oversized inflated block. Run `python3 -B -m unittest -v`. The batch lead snapshots each reported stage.
