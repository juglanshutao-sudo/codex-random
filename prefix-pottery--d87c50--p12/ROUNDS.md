# Iteration record

P12 · Prefix Pottery · batch 20261201-d87c50 · registration 460.

## V0 — Can a fixed cap retain provably minimal cost?

The package-merge mechanism returns code lengths for byte frequencies. A separate Cartesian-product oracle enumerates labeled length assignments, including incomplete feasible trees, for up to six symbols. Its criterion uses integer Kraft units. Before running, the expected result was equality with the least weighted bit length for all histogram/cap pairs in the declared grid. Edge cases include large weights, an infeasible cap, zero weights and the empty and singleton alphabets. The unbounded optimum on powers of two has a longest code of seven bits, making a four-bit cap an active constraint. See [oracle](oracle.py) and [captured run](evidence/v0.txt).

## V1 — From histogram to checked frame to recovered data

Added canonical assignment, PPF1 byte packing, checksum and strict decoder, plus CLI commands for book, pack, inspect and unpack. Empty, singleton, full 256-byte and independently trained alphabets round-trip. A published width vector and a manually packed nine-bit example check bit orientation. Twenty-one malformed frames exercise table, size, prefix, padding, checksum and truncation checks. The demo records exact payload and frame sizes for five caps on an original 1,504-byte stream. The four-bit code costs 4,508 bits, compared with 6,016 bits for fixed-width remapping and 3,884 bits at unrestricted depth. [Fresh verification](evidence/v1.txt) rebuilds five files byte-for-byte, matches three external weighted-cost examples and the 209 small oracle comparisons. The [independent V1 review](REVIEW.md) reproduced an exact 110-bit, five-symbol optimum and a manually constructed 17-bit payload, then found the aggregate-rendering issue addressed in V2.

## V2 — Close the reviewed decimal conversion failure

Affected review snapshot 3db73f019a32390d43441ec71a7b9dacc8b513a4. Two 4,300-digit weights parsed successfully but their 4,301-digit total raised ValueError during JSON rendering, outside the V1 command handler. I reproduced exit 1 with a traceback and empty stdout. The CLI now explicitly bounds each input weight at 4,300 decimal digits and allows up to 4,305 for exact aggregate rendering, covering 256 symbols multiplied by a width no greater than 255. Report serialization precedes file publication. A flat-model diagnostic also covers excessive JSON nesting.

The [CLI regression](test_numbers.py) reruns book and pack with a lower interpreter digit limit, checks the full 4,301-digit exact total, and verifies a three-bit packet trained on these giant weights. Oversize or deeply nested models return exit 2, empty stdout, and preserve a previous frame. [Captured rerun](evidence/v2.txt). Independent post-fix verification is recorded by the batch reviewer.

## V3 — Auditable optimality across the byte alphabet

V1’s independent length-vector oracle stopped at six symbols. V3 adds a user-facing independent tree-frontier audit for up to 256 symbols and caps through 16. The new recurrence selects the counts of leaves at each level, orders weights by the exchange argument, checks exact capacity and memoizes the remaining subtree cost. It shares neither packaging logic nor code assignments with the production optimizer. It matched the Cartesian oracle for all 209 small problems before the larger sweep.

[Raw inputs](evidence/audit-models.json) and [raw results](evidence/audit-costs.csv) cover 20 model/cap combinations across 48–256 symbols. The largest state count was 43,379; every independently computed optimum equalled the encoder cost. Twelve caps strictly increased cost above unrestricted Huffman. [Full verification](evidence/v3.txt) passes ten test methods, rebuilds every original example byte-for-byte and compares the two new audit artifacts with the published results. The format and the existing sample frame stayed byte-identical across the change.
