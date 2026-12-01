# Iteration record

## V0 • Cross-file feasibility

A four-record fixture placed one HTTP response, an unrelated response and two revisits in two input files. The spike selected the single-hop revisit, copied it and its origin with warcio, and reopened the miniature archive without its input streams. The first trial yielded an empty body because advancing ArchiveIterator exhausted its stream. Rewinding the saved record before writing corrected that failure. The reopened 29-byte body matched the original SHA-256. Removing the source file produced an explicit unresolved ID and exit 2. The spike lacked tuple lookup, collision handling, and byte-preserving output. [Raw output](evidence/v0.txt)

## V1 • Arbitrary-ID archive delivery

Implemented a metadata index, cycle-aware closure, actual payload digest checks, explicit target/date consistency, ambiguous and missing reports, and original-byte gzip members. A shipped three-member example spans a two-hop chain. The damaged-archive, conflicting-metadata, mixed-algorithm, member-range and deterministic reimport cases are in the unit suite. The independent warcio reader also reopened two Heritrix sample pairs and matched the origin bodies and retained headers. The standalone implementation is limited to the formats specified in the README. [Unit run](evidence/tests.txt) · [Heritrix run](evidence/heritrix.jsonl)
