# 限长码窑 · Prefix Pottery

给编解码器设计者的二进制前缀码实验台。输入字节频数和码长上限，查看每个字节的规范码字、单项位成本和最短总成本。工具能写入完整的 PPF1 帧，从帧还原原始字节，检查越界、填充和校验和。

A decoder with a four-bit codeword limit can distinguish 16 or fewer symbols, yet an unrestricted Huffman tree for the supplied 12 event tags reaches depth 11. Truncating those lengths would use 23 of 16 available Kraft units. Prefix Pottery reallocates the leaves and exposes the exact cost of the limit.

## Try the codebook on binary data

Python 3.10+ with its standard library. Tested on CPython 3.12.14 on Linux. From this directory:

```sh
python prefix.py book examples/counts.json --max-bits 4
python prefix.py audit examples/counts.json --max-bits 4
python prefix.py pack examples/events.bin /tmp/events.ppf --counts examples/counts.json --max-bits 4
python prefix.py inspect /tmp/events.ppf
python prefix.py unpack /tmp/events.ppf /tmp/events.restored
cmp examples/events.bin /tmp/events.restored
python -B verify.py
```

Omit `--counts` to train on the source file during packing. Model files map two-digit hexadecimal byte names to nonnegative integer counts. A count may have up to 4,300 decimal digits. The CLI reserves another five digits for weighted sums across the 256 byte values. This also applies when the interpreter starts with a different conversion threshold. Zero-frequency bytes receive no code. A supplied model may include bytes unused by the payload. A missing model byte stops packing. The default cap is 15, adjustable from 1 to 255. Every command emits JSON. The `book` costs refer to model frequencies. For a frame, counts and costs refer to actual decoded occurrences. Packing and unpacking read a full frame into memory and replace the named destination after validation and writing succeed.

## Read the size tradeoff

The [sample event log](examples/events.bin) is an original, deterministic synthetic stream of 1,504 one-byte event tags. Its 12 byte values span 00–ff, with four copies of a descending Fibonacci histogram. The [generator](demo.py) permutes this multiset in a fixed order. Read the [frame](examples/events.ppf), [decoded codebook and cost breakdown](examples/codebook.json) and [cap sweep](examples/cap-sweep.csv).

| Maximum bits | Payload bits | Extra bits over unrestricted | Total frame bytes |
|---:|---:|---:|---:|
| 4 | 4,508 | 624 | 615 |
| 5 | 4,012 | 128 | 553 |
| 6 | 3,904 | 20 | 539 |
| 8 | 3,896 | 12 | 538 |
| 11 | 3,884 | 0 | 537 |

A four-bit fixed-width remapping costs 6,016 payload bits. The four-bit prefix code uses 4,508 payload bits, plus four padding bits and a 51-byte header. The unrestricted reference builds an ordinary Huffman tree by repeatedly combining the lightest two groups. The experiment measures this distribution and its exact arithmetic. Header overhead can dominate short files.

## How the minimum is obtained

For positive weights and two or more symbols an optimal binary tree is full. A width of d consumes 2⁻ᵈ of Kraft capacity. Equivalently, give each symbol one coin of value equal to its frequency in every denomination 1/2, 1/4, …, 2⁻ᴸ. Selecting the first d denominations for that symbol adds d copies of its count to the objective and consumes 1 − 2⁻ᵈ total denomination. A full tree therefore targets total denomination n − 1.

Binary package-merge pairs the cheapest adjacent items of each denomination and merges those packages with the leaves at the next denomination. At the top, the cheapest 2n − 2 half-unit items fill the target. Expanding the selected packages gives each symbol’s width. Ties use byte order for leaves, and leaves precede equal-weight packages. Sorting costs O(n log n). The retained package tree takes O(nL) time and space after sorting, with L clamped to n − 1. Python integers keep weighted costs exact. A singleton uses the one-bit code 0. The empty alphabet encodes an empty message.

Canonical assignment visits (length, byte) pairs in order, moving the binary cursor to the next available word at each depth. Canonical ordering, complete-tree validation, packing and decoding are specified in [FORMAT.md](FORMAT.md). Bit cost is the weighted sum of widths; the model optimizes this term.

## Independently audit a larger model

The `audit` command emits the codebook and a second computation of its minimum cost. It handles up to 256 active byte values and caps 1–16. For example, `python prefix.py audit examples/counts.json --max-bits 4` reports 4,508 bits for both methods. The reported excess is the achieved cost minus the independent minimum. A disagreement exits with a diagnostic.

The [tree-shape solver](tree_cost.py) orders the weights from heaviest to lightest. At each depth it chooses how many currently available positions become leaves, gives those leaves the largest remaining weights, and doubles the unfilled positions for the next depth. Branches must fit the remaining leaves by the depth limit. The cost of every feasible choice is compared with an exact integer recurrence. The state records depth, number of assigned leaves and current positions. This costs up to O(Ln³) time and O(Ln²) memory, which is why the audit caps depth at 16. Packing supports the full 1–255 range.

The [reproducible sweep](audit_sweep.py) checks five models with 48–256 active symbols at four caps each. These include uniform bytes, a rank-law model, a model of signed sensor residuals, an original UTF-8 log and a long-tailed Fibonacci model. Both methods agree on all 20 costs, including 12 cases where the cap strictly raises the bit budget. For the 256-byte rank-law model, cap 9 costs 5,177,597 bits and cap 12 costs 3,961,653. The unrestricted cost is 3,894,307. [Exact input histograms](evidence/audit-models.json) · [Costs and state counts](evidence/audit-costs.csv)

## Check the evidence

`python -B verify.py` runs CLI and codec checks, a published code assignment, three published weighted costs, and an independent small oracle. It rebuilds all five sample artifacts in a temporary directory and compares their bytes. The oracle enumerates every labeled length vector in each small problem and retains every vector satisfying Kraft’s inequality, including incomplete trees. The 209 tested histogram/cap pairs cover count multisets over {1,2,5}, one to six symbols, and caps one to four where feasible. The scope excludes throughput claims, entropy coding across symbol boundaries and standard compression file formats.

[Current verification](evidence/v3.txt) · [V1 baseline](evidence/v1.txt) · [Iteration ledger](ROUNDS.md) · [Inspected references and source terms](REFERENCES.md)
