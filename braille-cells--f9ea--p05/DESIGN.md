# Braille Cells · design and acceptance

**Owner** `/root/p05`, project `20261201-f9ea0616-P05`, directory `braille-cells--f9ea--p05`. Python 3 standard library, one local CLI for a braille production proofreader. All coordinates use one-based physical page, line and cell. The review target is cell encoding and layout, with language transcription and embossing delegated to their specialist tools.

## Why a proofreader would use it

NLS asks producers to report the count of form feeds and the greatest line width and page height of a publication. BANA publishes two IPA braille volumes with different line widths. A proofreader can run a publication through the checker using its intended dimensions, open the Unicode proof in a text editor, and return the same cells and controls to BRF. The workflow documents a real requirement. Faster troubleshooting is an inference to test through accurate diagnostics. No user interviews or physical embossing trials were performed. [NLS BOPF 2022, §3.5.2](https://www.loc.gov/nls/who-we-are/guidelines-and-specifications/contract-specifications/braille-oeb-package-file-bopf-requirements-2022/) · [BANA IPA Braille downloads](https://brailleauthority.org/ipa-braille)

## Reference decisions · checked 2026-12-01 UTC

| Reference | Capability used | Boundary and design decision |
| --- | --- | --- |
| [Liblouis US BRF display table](https://github.com/liblouis/liblouis/blob/master/tables/en-us-brf.dis) | Canonical glyph for each of the 64 six-dot combinations | Check the full permutation against independent dot-number records. Reject unsupported lowercase and eight-dot data with coordinates. |
| [Unicode Braille Patterns chart](https://www.unicode.org/charts/PDF/U2800.pdf) | Each dot pattern, including the blank, has a distinct code point | Make a safe, reversible UTF-8 proof. Preserve hard line and page separators without guessing a language or normalization. |
| [BANA IPA volumes](https://brailleauthority.org/ipa-braille) | Finished publications have specific cell geometry | Verify on a published full volume. Configure width and height independently and locate each offending row/page. |
| [NLS BOPF requirements](https://www.loc.gov/nls/who-we-are/guidelines-and-specifications/contract-specifications/braille-oeb-package-file-bopf-requirements-2022/) | Metadata distinguishes terminated pages and maximum dimensions | Report form feeds separately from physical pages so that a missing terminal form feed is visible. The utility covers these measurements only. |

## Approach and acceptance

Use a byte/character scanner with explicit CR, LF, CRLF and FF handling. Counting display widths in a generic text editor loses page boundaries. Translating text to braille would change the user's source cells. Hard cases include a trailing FF or newline creating phantom positions, preserving a blank cell at the end of a line, malformed UTF-8, and distinguishing an unclosed final page from an explicitly blank one. Verify independently using known mappings, synthetic edge cases and a published BRF with stated dimensions.

1. Preserve bytes through decode and encode for every canonical ASCII byte 0x20–0x5F and every accepted combination of line/page separators. Reject ambiguous inputs before replacing output files.
2. Read file paths and standard input. Save a UTF-8 cell proof, reopen it, encode it and byte-compare it with the original. Provide accessible plain text or JSON diagnostics for width, height and invalid cells.
3. Measure complete page geometry and flag each overlong row and each overfull page at its first excess location. Preserve terminal page breaks and significant blanks. Report whether the file ends with a form feed.
4. Reproduce dimensions published for BANA's 28×25 IPA Part 2 introduction. Verify the 64-entry map against Liblouis's independent display table. Bundle original examples and measured evidence, with an optional recheck of the upstream files.

V0 will test the bijection and geometry on exact bytes. V1 will exercise the CLI and saved artifacts. V2 will resolve independent review findings. V3 will improve reliability or depth against a measured production case.

## Pre-implementation source probes

Source bytes were fetched in memory with `urllib.request.urlopen`. A reference count split each file on byte `0C`, omitted the empty suffix after the last page break, then used `bytes.splitlines()` on each page and measured line lengths including trailing blanks. Neither volume contained bytes outside the canonical repertoire and CR/LF/FF. Both end with FF.

| Published volume | Bytes | Pages | Greatest row / page | SHA-256 |
| --- | ---: | ---: | --- | --- |
| [IPA Part 2 Introduction](https://brailleauthority.org/sites/default/files/ipa/ipa-tactilepp.brf) | 6,257 | 13 | 28 cells / 25 rows | `b8227548db9045a3c01e7f9d0c82195fe4da872ae87e68b084492386867f35a0` |
| [IPA Part 1](https://brailleauthority.org/sites/default/files/ipa/ipa_ueb.brf) | 81,770 | 116 | 40 cells / 25 rows | `2ddd7ece1349b23c1a9c64ff49afda75931870db791e6cf587d83de1195ef9cd` |

The [Liblouis table revision](https://github.com/liblouis/liblouis/blob/a03664ec0f5d3df0960fe1350e443c6bc11a4d4d/tables/en-us-brf.dis) is pinned for the optional external comparison. Published sample contents are fetched on demand. The repository will contain original examples plus measured results for independent reproduction.
