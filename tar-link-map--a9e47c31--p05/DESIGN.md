# Tar Link Map design and prior work

A restore operator wants one pathname from an old filesystem backup. The archived pathname may be a hard link. Its data belongs to a different record and that record's name may occur again later. GNU tar documents a selective extraction failure for exactly this case. The need is documented workflow friction. Our inference is that ordinal-level provenance will help operators inspect this decision offline. We have no interview or adoption data. [GNU tar 1.35, Hard Links](https://www.gnu.org/software/tar/manual/html_chapter/Formats.html#hard-links)

## References studied on 2026-12-01

- GNU tar shows a real selective restore failing when the earlier content-bearing name is absent. Its listing displays link targets. The on-disk extractor also supplies an independent reference for our predicted final inode groups. Our analysis retains overwritten occurrences. [GNU tar archive formats](https://www.gnu.org/software/tar/manual/html_chapter/Formats.html#hard-links)
- CPython's tarfile supplies ordered TarInfo objects and exposes the link target independently of the member name. Its name lookup chooses the last matching record. We use the standard header decoder and make the producing ordinal visible across name reuse. Python supports a broader set of formats. [Python tarfile](https://docs.python.org/3/library/tarfile.html#tarfile.TarFile.getmember)
- Libarchive's bsdtar supports streamed multi-format restore and an unlink-first switch. That switch makes the restore policy an explicit operator choice. We narrow the forecast to one policy, one tar dialect and an empty POSIX destination. Our test oracle uses the installed GNU implementation. [Libarchive bsdtar manual](https://github.com/libarchive/libarchive/blob/master/tar/bsdtar.1)

## Decisions

Use an offline Python CLI and POSIX ustar. Read headers strictly and skip payload bytes by their sizes. Parse only regular files, directories and hard links. Replay a fresh inode per regular file, and for each link bind its name to the inode at the target name at that instant. Maintain a predecessor for each binding operation. Show final names by inode, bytes deduplicated by inode, ordered records and a reproducible diagnosis on an unsupported record. A later pass can walk predecessors for a selective restoration manifest. It must identify instances of repeated names precisely.

A plain path-to-target graph loses a previous target when a file name is reused. Extracting a whole archive would consume storage and would answer the question after touching the filesystem. The constrained replay model makes the policy and limits inspectable and runs independently of an extractor.

## Acceptance

Compare the checked-in harmless fixture and deterministic generated archives to GNU tar 1.35 with --unlink-first on fresh scratch directories. Compare path grouping by device/inode and file bytes. Check failed scans have no partial success output. Show what a person selecting an alias needs, including whenever other names will be created by replaying the prerequisite records. V0 observed an old binding surviving a later rewrite in the supplied probe.
