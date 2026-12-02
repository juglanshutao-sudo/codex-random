# Primary references actually read

Read on 2026-12-02. These are method and workflow references; this project does
not embed their source code or implement their repository formats.

| Reference and exact URL | Actual reading | Applied decision and remaining gap |
| --- | --- | --- |
| Xia et al., USENIX ATC 2016, *FastCDC* — https://files.usenix.org/s3fs-public/cdn/atc16-paper-xia.pdf | Abstract/introduction, §4 normalized chunking, Algorithm 1 (printed p108), §5 setup/metrics and table discussion. Not all 15 pages; no paper dataset rerun. Original brief PDF URL returned 404; official USENIX CDN copy was read. | Gear, sub-minimum skipping, two normalized masks and maximum cutoff. Explicit lookahead boundary convention and own fixed Gear table. No claim to authors' throughput or byte compatibility. |
| Restic design — https://github.com/restic/restic/blob/master/doc/design.rst | Repository format, snapshots, trees/data, locks, read/write ordering invariants, backups/deduplication and threat model. | Immutable objects; durable data → trees → snapshot publication; hash verification. We do not implement encryption, remote backends, indexes/packs or mature retention. |
| Borg stable architecture — https://borgbackup.readthedocs.io/en/stable/internals/data-structures.html | Repository transaction/segment/commit semantics, archives/items/chunks, fixed/buzhash algorithms, file cache and memory formulas. The page identified itself as 1.4.5. | Separate content identities from boundary hash, account metadata and chunk count, never show partial transactions. We use immutable files, not Borg's journal/segment format. Stable page documents buzhash; no assertion that stable Borg defaults to FastCDC. |

## Concrete demand and workflow evidence

- https://restic.readthedocs.io/en/stable/040_backup.html — read first backup,
  repeat unchanged backup and reported processed/added/stored bytes. This
  directly supports versioned-directory snapshots and accounting separately for
  input, deduplication and compression.
- https://restic.readthedocs.io/en/stable/050_restore.html — read restore by ID,
  target and latest, sparse restore, and warning that an interrupted in-place
  restore can be partial. Our absent-target staged restore is a deliberately
  narrower workflow choice.

Our inference: a transparent, offline teaching/inspection tool is useful for
checking why asset histories do or do not deduplicate. These sources establish
the underlying workflow, not validated customer demand for this implementation.

## Attribution and licensing

FastCDC is an existing published algorithm, not our invention. The masks are
explicit algorithm parameters from Algorithm 1; the Gear table and C++/Python
implementation are independently written. The paper remains its authors'/USENIX
copyrighted work and is linked, not redistributed. Restic and Borg are read as
design references, with no copied source or redistributed documentation. Our
project source is MIT; that grant does not cover linked third-party material.
No external datasets or licensed images are bundled; all demo histories are
deterministically generated original fixtures.
