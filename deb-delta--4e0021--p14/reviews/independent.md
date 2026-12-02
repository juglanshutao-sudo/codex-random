# Independent V1 review

Changes requested. Two genuine Debian packages exposed a line-parsing bug in the declaration audit. The distributed package comparison and seven tests reproduced successfully.

Reviewer /root/playlist, 2026-12-02. I did not implement P14. I independently unpacked the tree with `git -C /workspace/heliograph archive '2eda441216964cbe8121e7afbedf427fca15f8a0:deb-delta--4e0021--p14' | tar -xf - -C /tmp/playlist-p14-review`. Linux, CPython 3.12.14, dpkg-deb 1.22.22. I inspected the CLI, ar/tar bounds and path indexing, semantic comparison, documentation, original build fixtures and MIT license. The code uses standard-library readers plus a local zstd executable for the zstd case. I read the Debian descriptions of the required archive sequence and formats, LF-delimited declarations, absence of an optional MD5 manifest, and the conffile removal flag. [deb(5)](https://manpages.debian.org/trixie/dpkg-dev/deb.5.en.html) · [deb-md5sums(5)](https://manpages.debian.org/trixie/dpkg-dev/deb-md5sums.5.en.html) · [deb-conffiles(5)](https://manpages.debian.org/trixie/dpkg-dev/deb-conffiles.5.en.html)

## Actual workflow

```sh
cd /tmp/playlist-p14-review
python -B test_debdelta.py
python -B debdelta.py --json examples/left.deb examples/right.deb > /tmp/playlist-p14-review-demo.json
python /tmp/playlist-p14-case.py
python -B debdelta.py --json /tmp/playlist-p14-inputs/before.deb /tmp/playlist-p14-inputs/after.deb
```

The seven test methods passed. The sample exited 1. I reopened the exported JSON and compared it with evidence/demo.json; both contained the same seven findings and two source audits. The left checksum matched and the right was stale. The script change, the altered default configuration, and both the installed message and its mode were individually attributed.

I independently built packages using dpkg-deb --root-owner-group -Zgzip --build. Two simple report rows were reordered across a new pair of archives, with unchanged payload bytes "good" in files a and b. The first report contained line 1 /a match and line 2 /b mismatch. The second contained line 1 /b match and line 2 /a mismatch. The records were accurate. A release engineer must currently join the two audits by path to identify the introduced /a and repaired /b discrepancy. The line number would be an incorrect join key. A truncated 100-byte archive exited 2, identifying the ar header at byte 72.

## Blocking input cases

1. Put the UTF-8 sequence E2 80 A8 (U+2028) between the words "portable" and "labels" inside the Description line of DEBIAN/control. Leave the actual line endings as LF. dpkg-deb accepted and built the package; `dpkg-deb -f control.deb Description` returned the entire description unchanged. Comparing this package with itself exited 2 and emitted "invalid control field line 'labels'".
2. Use a plain relative pathname containing that same UTF-8 sequence between "zone" and "three.txt". Write its correct checksum and full pathname on one line in DEBIAN/md5sums. GNU `md5sum --check DEBIAN/md5sums` found and verified the file. Deb Delta reported a missing path ending at "zone" and a malformed line 2, despite the manifest having just one record. It also treated the real file as unlisted.

Both failures originate in Python str.splitlines(), which also splits at Unicode and several other non-LF characters. Split physical records according to each file's grammar and preserve the original pathname and field bytes through their respective supported encodings. Add regressions for the UTF-8 control field and declaration path and verify the same record parser in conffiles. The two failing files are /tmp/playlist-p14-inputs/control.deb and manifest.deb. The independent construction driver is /tmp/playlist-p14-case.py. To reconstruct them, generate the Description or member path above, put the lowercase MD5 of the payload bytes "ordinary local text\n" then two spaces and the relative path into DEBIAN/md5sums, and build a package. No package was installed.

The original demo, seven tests, truncation and reordered-ASCII results may be reused unchanged as baseline observations. Acceptance requires running the corrected program on both genuine Unicode examples and checking the reopened report against dpkg/MD5 independently. Hardware failure, every tar dialect and large package archives were outside this pass.
