# Address Mosaic

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

把引导程序、应用等 Motorola S-record 片段合并为一个可核对的稀疏映像。遇到矛盾字节，报告会列出地址、每个输入文件、行号和十六进制值。可以只做审计，也可以在数据一致时写出合并文件。

Requires Python 3.9+ with its standard library. Run commands from this directory. GNU objcopy is optional for the independent extraction check.

## Merge a loader and application

```sh
python3 mosaic.py examples/loader.s19 examples/app.s19 -o joined.s19 --report audit.json
```

The example shares two identical bytes. It places eight bytes at 0x1000 and eight at 0x1010, with execution starting at 0x1000. The intervening eight addresses stay unmapped. JSON ranges use an inclusive start and an exclusive end. Each source has a stable per-run ID, input filename, original SHA-256, record counts, header bytes and execution metadata. [Canonical output](evidence/joined.s19) · [JSON audit](evidence/clean.json)

## Trace a contradiction

```sh
python3 mosaic.py examples/loader.s19 examples/app.s19 examples/patch-conflict.s19 --report conflict.json
```

The shipped sample returns exit code 1. At 0x1005 the loader supplies 31 and the patch supplies 32. At 0x1007 the loader and application both supply FF, and the patch supplies FE. The JSON lists every contributor to each conflict interval with raw bytes in address order. The terminal shows the first twelve intervals. Resolve input bytes upstream and rerun. [Terminal transcript](evidence/conflicts.txt) · [Full conflict journal](evidence/conflicts.json)

## Choose the execution address

```sh
python3 mosaic.py examples/loader.s19 examples/upper.s37 --entry 0x1000 -o mixed.s37
```

The low image declares 0x1000 and the high fragment declares 0x01000000. Without the explicit choice the audit reports an execution conflict. A consensus among all specified entries is used automatically. A fragment may omit its termination record. If all do, output omits the entry unless you provide one. An entry may point outside the mapped data, such as to a preinstalled loader.

## Format and output contract

- One block per input file, with an optional leading S0, one or more S1/S2/S3 records containing at least one byte overall, an optional S5/S6 count and optional S7/S8/S9 termination. Mixed data widths are accepted if the terminator matches the widest one. Counts include zero-length data records. Blank lines, CRLF and lowercase hex digits are accepted.
- Record byte counts, one's-complement checksums, the typed address limit and the ordering of control records are checked. A payload wrapping a typed address is rejected. Inputs consist of plain record lines with uppercase S, without inline comments.
- Output has a standard ADDRESS MOSAIC header, ascending mapped bytes, one count record and the resolved termination record when one exists. Original S0 payloads stay available in the JSON. Use `--width 16|24|32` for a fixed output family. The default `auto` chooses the smallest width able to represent every output address and entry. `--record-bytes N` selects payload length, default 32, with maxima of 252/251/250 bytes for 16/24/32 bits.
- Exit code 0 means clean audit, 1 means byte or entry disagreement, 2 means invalid input, options or I/O error. Conflicts can update the requested report while preserving any previous image at the output path. A malformed source leaves both destinations untouched. Successful writes replace each individual file atomically. The image SHA-256 in the report identifies the exact canonical bytes.
- Memory use follows input records, mapped data and overlap evidence. Holes contribute no storage. Dense intersection patterns can produce large reports because they retain all witnesses. Output is file based. Device programming and address relocation are outside this tool's scope.

## Reproduce the checks

```sh
python3 -B checks/test_mosaic.py
python3 -B checks/v0_sparse.py
python3 -B checks/extract_reference.py
```

The test suite includes fixed independently encoded records, invalid state transitions, format and width limits, count rollover, canonical re-emission, previous-output preservation and 300 seeded comparisons with a separate per-byte model. The optional final command uses an installed GNU objcopy to decode a fresh merge and compare all 24 bytes, including zero-filled gaps in the flat output. [Independent extraction](evidence/gnu-extraction.json) · [Workflow sources and comparisons](REFERENCES.md) · [Development log](VERSIONS.md)

### Publication and recovery

Both destination directories must exist. When writing the image and report together, the command stages and flushes both files before replacing either destination. A staging failure preserves both previous versions. The image is installed first. If the process stops or the report rename fails after the image rename, the prior report can remain next to a new image. Compare its output_sha256 with the image and rerun the same command to refresh the report. Use distinct destinations for simultaneous jobs. Export options --record-bytes and --width require -o.

## Verify a separately packaged image

```sh
python3 mosaic.py examples/loader.s19 examples/app.s19 --compare evidence/joined.s19 --report comparison.json
python3 -B checks/gnu_interop.py
```

Use --compare with an S-record produced by a build or packaging step. Equivalent images can have different record widths, chunks, order, headers and file hashes. Comparison checks the mapped bytes, holes and execution entry. The command returns 0 on agreement and 1 on a semantic difference. JSON identifies the candidate by SHA-256, lists every missing, extra or changed half-open interval, and gives its entry separately. A missing entry differs from an explicit zero. A contradictory source set returns its ordinary conflict audit. A malformed or internally contradictory candidate returns exit 2. --compare and -o are mutually exclusive.

The optional GNU compatibility suite builds inputs with objcopy, merges them, re-extracts the original bytes, and compares the repackaged images. It covers 16-, 24- and 32-bit addresses, both address-width transitions, 0xFFFFFFFF, and S6 count emission. A sparse GNU-to-GNU repackaging through the merged S-record preserves two ranges and their entry across a near-4-GiB gap. [Example comparison](evidence/compare.json) · [Six interoperability cases](evidence/gnu-interop.json) · [Independent V1 review](reviews/p08-v1.md)
