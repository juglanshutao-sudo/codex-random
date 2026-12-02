# P08 · Hunk Lamp — independent experience review

**Blocked** at `49cd4f5276955c16e6a1ada8ae095c8dfdb0bf88`. Reviewer `toolsreview`, independent of implementation. Reviewed 2026-12-02 on CPython 3.12.14 using a private project archive. Scope included Git destination coordinates, missing/zero counters, real coverage acquisition, policy exit status, malformed input and demand.

## Open finding · truncated Git patch passes CI policy

Owner P08. In `hunk_lamp.py`, `parse_patch` treats any consumed Git metadata row as sufficient proof that a section lacking file headers is metadata-only. An index line bearing different old and new blobs alone does not establish a complete metadata-only change.

```sh
printf '%s\n' 'diff --git a/x b/x' 'index 1111111..2222222 100644' > /tmp/truncated.patch
python3 -B hunk_lamp.py /tmp/truncated.patch sample/run.info --format json --fail-on uncovered --fail-on absent
```

Observed exit 0, zero changed lines, one metadata-only section, empty file list. The same result reproduced by taking exactly the first two lines of a real Git text diff. Its complete version reported an uncovered line and exited 1. An interrupted artifact can therefore turn a failing review into a passing one. A malformed-input status of 2 should identify the incomplete section. Check the actual metadata pattern before accepting a section without text, preserve valid mode-only, empty-file, binary-summary and pure-rename sections, and cover truncation in a CLI regression case. A finite artifact ending at a fully formed file boundary is inherently harder to detect; this finding concerns an identifiable incomplete section.

## Verified behavior and evidence

- Ran `python3 -B tests/check.py`. All eight test methods passed, including 300 randomized coordinate cases. Ran the sample through both output modes and compared complete text and JSON byte-for-byte to the saved evidence. The seven added lines produced 3 covered, 1 uncovered, 1 uninstrumented and 2 absent, with 75% measured coverage. The mixed-version trace exited 2. Examined both coordinate counters, hunk ordering, new-side path normalization and trace compatibility tracking.
- On a separate temporary copy of the two new sources and `sample/check_run.py`, ran coverage.py 7.10.7 with `coverage run --include=severity.py check_run.py` then `coverage lcov`. The regenerated trace equaled the shipped trace byte-for-byte. Ran `evidence/compare_reference.py` using diff-cover 9.7.1. It reproduced severity.py lines 5, 6, 7, 8, 16 and retry_window.py lines 1, 2.
- Independently generated a three-hunk patch with `git diff --no-index -U1 old-text new-text`, deleting three leading lines, inserting header-like text, deleting two intervening lines and appending a line without a final newline. Supplied old-file line 1 with 99 hits and new-file lines 1 and 2 with 0 and 9 hits. Correct destination rows were (1, “-- literal”, uncovered), (2, “++ literal”, covered) and (16, “append”, uninstrumented). The complete file exited 1 under the uncovered criterion, and a deliberately negative old hunk range exited 2.
- Consulted the diff-cover maintainer's code-review workflow, Git's documented header/index/rename forms and LCOV's trace record specification. They support the saved patch and coverage-report workflow. The claimed advantage of displaying four states together remains an inference about reviewer convenience. [diff-cover](https://github.com/Bachmann1234/diff_cover) · [Git patch format](https://git-scm.com/docs/diff-format) · [LCOV geninfo](https://manpages.debian.org/unstable/lcov/geninfo.1.en.html)

Coverage here is line-level. A matching source path cannot establish that a trace came from a particular destination revision when the build supplies no revision identity.

## Retest · finding closed

**Approved** at `98a80777f361614cbf2a005d7aba643afcc0a047` on 2026-12-02 by independent reviewer `toolsreview`. Used a new archive of only P08. Reviewed the new `complete_metadata_section` classifier and ran the original two-line artifact with both failure policies. It now exits 2, prints an incomplete-section diagnostic at patch line 1 and leaves stdout empty. The full original three-hunk patch still exits 1 on the genuine uncovered line, with 50% measured coverage. Independently truncated a 75%-similar rename and a mode change followed by changed-blob index metadata. Both returned 2.

Produced four additional metadata-only fixtures with Git 2.56.1 `diff --no-index` from actual binary files, an empty-file creation, an empty-file deletion and two same-content files with different modes. Each returned 0 with one metadata-only section. Separate 100%-similar rename and copy fixtures also returned 0. Re-ran `python3 -B tests/check.py`: all nine checks passed. Sample JSON still matched the saved file byte-for-byte, and the external diff-cover coordinate comparison again matched all seven additions. No open blocker within the documented input scope.
