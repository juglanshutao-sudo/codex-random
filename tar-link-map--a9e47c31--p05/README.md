# Tar Link Map

Given an uncompressed POSIX ustar backup, predict which restored file names share an inode and which record supplied their bytes. The CLI reads headers and seeks over payloads. It only opens the input for reading. A repeated archive name can produce two content generations that are both live under different names.

## Try the bundled backup

Python 3.10+ on POSIX. The CLI uses the standard library. Run these commands in this directory.

```sh
python3 tar_link_map.py examples/edition.tar
python3 tar_link_map.py --json examples/edition.tar
```

In the example, record 2 writes the first edition, record 3 links a proof to it and record 4 replaces the master. Record 5 links the review copy to the proof. The final master has 7 bytes. The proof and review still share the first 6-byte edition. The 6-byte cover has its own inode. All four names together reference 19 bytes of unique live payload. [Complete example output](evidence/demo.txt) · [Fixture source](examples/make_example.py)

The JSON report gives every member's one-based number, header byte offset, canonical name, type, size, target, previous binding and content origin. Link rows also have a source, the record that established the target binding in effect at that moment. Origin numbers are logical inode identifiers within one archive. The final cohorts include every live file name and its content-bearing origin. Byte totals exclude directories, allocation overhead and superseded data with no surviving link.

## Forecast policy

Assume an empty writable, case-sensitive POSIX destination on one filesystem, sufficient space, and GNU tar with `--unlink-first`. Each regular-file record gives its name a fresh inode. Each hard-link record binds to the target's current inode. Link names resolve from the archive root. Owner, permissions, ACLs, times, quotas and filesystem limits are outside the forecast. Python tarfile has different overwrite behavior on the supplied V0 fixture. [Comparison with two extractors](evidence/v0.txt)

The scanner accepts seekable uncompressed archives with POSIX ustar magic/version, regular files, directories and zero-payload backward hard links. Printable UTF-8 names are required. Leading or interior dot components and repeated relative slashes are normalized. Absolute paths, parent components, file/directory collisions, replacing nonempty directories, forward or missing targets, self-links, extended/sparse entries, symlinks, compression and concatenated archives are outside the model. The scanner checks header checksums, declared file extents and a two-block end marker followed by whole zero blocks. File payloads have no content checksum in this model. Exit 0 returns a report. Exit 2 writes a diagnostic to stderr, with no partial report.

## Reproduce

```sh
python3 -B -m unittest -v test_tar_link_map
python3 evidence/v0_probe.py
```

The verification uses GNU tar on harmless generated fixtures in temporary directories. It checks path-to-inode partitions and content bytes after 24 seeded 24-member restores. It also checks an archive produced directly using GNU tar. The V0 probe additionally requires Python 3.12+ for the data filter. [Prior work, need and design](DESIGN.md)

## Restore selected names

```sh
python3 tar_link_map.py examples/edition.tar --select edition/review
python3 tar_link_map.py examples/edition.tar --select edition/master --select edition/review --json
```

For the review copy alone, use records **2, 3 and 5** in archive order. This creates two prerequisite names, including a master containing the *first* edition. If you also require the final master, select both names. The plan then includes record 4, which restores the second edition under the master name. Selecting by pathname alone can include the wrong occurrence. [Review-only transcript](evidence/selection.txt) · [Two-name JSON manifest](evidence/selection.json)

The planner walks backward from each requested final binding through the specific records that supplied its link targets. Shared prerequisites appear once. The JSON contains the physical archive span for each required header plus its padded payload, and the resulting origin for each selected or incidental file name. Spans exclude end markers. Verification copies those spans into a temporary test archive with two zero end blocks and checks the real GNU restore. The manifest describes file names, content and hard-link identity. Parent directories are created implicitly with extractor defaults. Selection omits directory ownership and timestamps.

## Iterations

V0 compared the same overwrite using two extractors. V1 added strict ustar scanning, full replay and machine-readable cohorts. V2 addressed an independent finding that GNU refuses to unlink a nonempty directory when an explicit directory record is revisited. Five GNU fixtures cover occupied, empty and root directories. V3 added ordinal-level selective plans. Four reduced-archive GNU restores verified both incidental and requested names, contents and inode partitions. The final suite ran 12 tests. [V0 comparison](evidence/v0.txt) · [V1 test record](evidence/v1-tests.txt) · [V2 test record](evidence/v2-tests.txt) · [V3 test record](evidence/v3-tests.txt)
