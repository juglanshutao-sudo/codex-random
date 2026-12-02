# Iteration record

## V0 • Cross-file feasibility

A four-record fixture placed one HTTP response, an unrelated response and two revisits in two input files. The spike selected the single-hop revisit, copied it and its origin with warcio, and reopened the miniature archive without its input streams. The first trial yielded an empty body because advancing ArchiveIterator exhausted its stream. Rewinding the saved record before writing corrected that failure. The reopened 29-byte body matched the original SHA-256. Removing the source file produced an explicit unresolved ID and exit 2. The spike lacked tuple lookup, collision handling, and byte-preserving output. [Raw output](evidence/v0.txt)

## V1 • Arbitrary-ID archive delivery

Implemented a metadata index, cycle-aware closure, actual payload digest checks, explicit target/date consistency, ambiguous and missing reports, and original-byte gzip members. A shipped three-member example spans a two-hop chain. The damaged-archive, conflicting-metadata, mixed-algorithm, member-range and deterministic reimport cases are in the unit suite. The independent warcio reader also reopened two Heritrix sample pairs and matched the origin bodies and retained headers. The standalone implementation is limited to the formats specified in the README. [Unit run](evidence/tests.txt) · [Heritrix run](evidence/heritrix.jsonl)

## V2 · resolve through mixed digest declarations and check HTTP framing

The independent reviewer supplied a working mixed-algorithm chain rejected by V1 and an incomplete HTTP body accepted by V1. Resolution now checks the terminal HTTP body in the outer record’s digest algorithm. The parser checks conflicting or inconsistent HTTP content lengths, status-specific empty bodies and unsupported transfer codings. Header-only revisits remain usable. The updated suite exercises ambiguity, cycles and incorrect digests as well as both reported defects.

## V3 · verify original selection and location

Added an independent-seed audit command to rebuild closure from the original collection and check delivered sources, raw offsets, hashes, origins and edges against it. Local replay of the shipped example matched the saved source audit byte for byte. Twenty tests pass. Two original Heritrix pairs reopened in warcio with 68,639 and 75,331 bytes respectively; removing each origin exited 2. [Raw tests](evidence/tests-v3.txt) · [Interop rerun](evidence/v3-heritrix.jsonl)
