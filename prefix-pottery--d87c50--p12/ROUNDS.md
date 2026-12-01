# Iteration record

P12 · Prefix Pottery · batch 20261201-d87c50 · registration 460.

## V0 — Can a fixed cap retain provably minimal cost?

The package-merge mechanism returns code lengths for byte frequencies. A separate Cartesian-product oracle enumerates labeled length assignments, including incomplete feasible trees, for up to six symbols. Its criterion uses integer Kraft units. Before running, the expected result was equality with the least weighted bit length for all histogram/cap pairs in the declared grid. Edge cases include large weights, an infeasible cap, zero weights and the empty and singleton alphabets. The unbounded optimum on powers of two has a longest code of seven bits, making a four-bit cap an active constraint. See [oracle](oracle.py) and [captured run](evidence/v0.txt).

## V1 — From histogram to checked frame to recovered data

Added canonical assignment, PPF1 byte packing, checksum and strict decoder, plus CLI commands for book, pack, inspect and unpack. Empty, singleton, full 256-byte and independently trained alphabets round-trip. A published width vector and a manually packed nine-bit example check bit orientation. Twenty-one malformed frames exercise table, size, prefix, padding, checksum and truncation checks. The demo records exact payload and frame sizes for five caps on an original 1,504-byte stream. The four-bit code costs 4,508 bits, compared with 6,016 bits for fixed-width remapping and 3,884 bits at unrestricted depth. [Fresh verification](evidence/v1.txt) rebuilds five files byte-for-byte, matches three external weighted-cost examples and the 209 small oracle comparisons. The independent V1 review is pending.
