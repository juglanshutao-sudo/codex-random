# Block Atlas

Data engineers who inherit a blocked gzip archive can reconstruct a lost .gzi sidecar and read an exact byte interval without expanding the archive to disk. The bgzip manual demonstrates precisely this with a system word list, a rebuilt index, and four bytes at offset 367635. This is a documented workflow, inspected December 1, 2026. [HTSlib manual and examples](https://www.htslib.org/doc/bgzip.html#EXAMPLES)

## Comparisons and target

- HTSlib bgzip encodes .gzi as little-endian 64-bit compressed/uncompressed boundary pairs. Its index writer documents variation in terminal bookkeeping. Compare both directions of actual extraction with bgzip, including on an archive bgzip created. Block Atlas works on existing local archives and provides an explicit full-verification command. [bgzip manual](https://www.htslib.org/doc/bgzip.html#GZI_FORMAT) · [HTSlib 1.22 writer](https://github.com/samtools/htslib/blob/1.22/bgzf.c#L2387-L2411)
- HTSJDK 4.3.0 GZIIndex omits the implicit origin and maps absolute uncompressed addresses to block-local offsets. Use the same origin and coordinate convention in a standalone command with binary output. [HTSJDK implementation](https://github.com/samtools/htsjdk/blob/4.3.0/src/main/java/htsjdk/samtools/util/GZIIndex.java#L119-L198)
- Rust noodles chooses the last boundary at or below a query. Its documented examples distinguish a block's compressed start and the distance into its uncompressed data. Use this boundary rule and exercise slices spanning multiple blocks. [noodles index query and examples](https://docs.rs/noodles-bgzf/latest/src/noodles_bgzf/gzi/index.rs.html#14-42)

## Contract and validation plan

Validate each member's BC size, complete raw DEFLATE stream, CRC32, ISIZE, and a strictly terminal canonical marker before publishing an index. Consume at most 65,536 inflated bytes per member. Write data-block boundaries after the first block. Read zero-based absolute byte intervals even when the interval ends inside another member. Reject truncated and ordinary gzip inputs and invalid sidecar lengths. Full validation can establish that all coordinates match a particular file. Fast reads trust the supplied file/index pairing.

Use original blocks containing abcd / EFG / hijkl and a canonical empty marker. Assert two boundary records, dEFGhi at (3,6), hi at (7,2), and empty output at (12,0). Compare all valid intervals with sequential gzip decoding. Inject CRC, ISIZE, BC and terminator faults. Compare a real bgzip rebuild and slice, and record tool versions and repeatable inputs. [SAM specification, BGZF](https://samtools.github.io/hts-specs/SAMv1.pdf#page=14)

Scope is generic bytes. The CLI requires seekable local files and supports BGZF's standard header flags, including extra subfields alongside BC. Genome coordinates and format-specific record queries are outside the byte-range interface.
