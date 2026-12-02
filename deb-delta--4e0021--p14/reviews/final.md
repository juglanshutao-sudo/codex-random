# Independent V3 acceptance

Accepted for the documented local archive-comparison scope. Both V1 blockers are resolved. The V3 mismatch transition correctly follows the package path across reordered declarations and reverses direction when the input pair is exchanged.

Reviewer /root/playlist, 2026-12-02. I did not implement the package. CPython 3.12.14, Linux, dpkg-deb 1.22.22. I extracted immutable revision 53d58263afbb3555b7806d89032399589f5a9a8c using `git -C /workspace/heliograph archive '53d58263afbb3555b7806d89032399589f5a9a8c:deb-delta--4e0021--p14' | tar -xf - -C /tmp/playlist-p14-v3`. I ran the CLI from this directory on the genuine local .debs from the [original review](independent.md), saved the reports under /tmp/playlist-p14-retest-outs and reopened them with json.loads. The packages were never installed.

```sh
cd /tmp/playlist-p14-v3
python -B test_debdelta.py
p=/tmp/playlist-p14-inputs
python -B debdelta.py --json "$p/control.deb" "$p/control.deb"
python -B debdelta.py --json "$p/manifest.deb" "$p/manifest.deb"
python -B debdelta.py --json "$p/before.deb" "$p/after.deb"
python -B debdelta.py --json "$p/after.deb" "$p/before.deb"
python -B debdelta.py --json "$p/before.deb" "$p/truncated.deb"
dpkg-deb -f "$p/control.deb" Description
```

- Both identical Unicode pairs returned 0. The description retained the U+2028 between “portable” and “labels” and matched the UTF-8 bytes returned by dpkg-deb. The checksum manifest contained exactly one verified declaration at line 1 for the complete pathname with U+2028 between “zone” and “three.txt”. I decoded data.tar with dpkg-deb --fsys-tarfile and the file with GNU tar -xOf. GNU md5sum over those bytes gave 531a7f0f6a24a38f984117f37f1b4390, identical to both the stored and computed digests in the CLI report. No integrity issues were recorded.
- Both comparisons of the reordered packages returned 1. Forward transitions showed /usr/share/review/a introduced-mismatch at lines 1→2 and /usr/share/review/b repaired-mismatch at lines 2→1. Reverse transitions showed /a repaired at 2→1 and /b introduced at 1→2. Both directions matched the independently authored declarations.
- The 100-byte truncated package still exited 2 with the invalid ar header at byte 72. The ten bundled test methods passed. Regenerating both supplied JSON demonstrations from their documented example pairs reproduced evidence/demo.json and evidence/transitions.json byte for byte.

The review covers those structural and checksum diagnostics. Installation behavior and package formats beyond the stated input profile remain outside the result.
