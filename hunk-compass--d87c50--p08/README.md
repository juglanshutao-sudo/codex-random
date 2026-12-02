# Hunk Compass

Hunk Compass helps downstream package maintainers inspect a patch after its target file has changed upstream. Give it the current text and a unified diff. It reports all exact placements of each hunk, then optionally constructs a separate candidate file for review.

## Try the maintenance fixture

The shipped example tunes an archive job and its retry policy. The downstream configuration has acquired two introductory comments and an independent cache setting. Run these commands from this directory on Linux with Python 3.9 or newer. The reconstruction command needs a fresh output name.

```sh
python3 compass.py fixtures/current.ini fixtures/tune.patch
tmpdir=$(mktemp -d)
python3 compass.py fixtures/current.ini fixtures/tune.patch --output "$tmpdir/candidate.ini"
cmp "$tmpdir/candidate.ini" fixtures/expected.ini
python3 -B -m unittest -v
```

Both hunks have one possible placement. The archive context begins at source line 4, two lines after the patch's old coordinate. The retry context begins at source line 13, three lines after its old coordinate. The first hunk adds a line, moving the second change one more line in the reconstruction. The expected file retains the downstream cache budget and eviction policy. [Captured plan](evidence/plan.json) · [Reconstructed file](evidence/reconstructed.ini)

## Reading a plan

Each hunk has its header, old and new line counts, declared old start, every matching 1-based start in the **supplied source**, and its status. For a unique match, `offset` equals the actual source start minus the declared old start. File and result hashes use SHA-256. The header labels are descriptive. The caller selects both input files explicitly.

| Hunk status | What the maintainer sees |
| --- | --- |
| `unique` | One occurrence of all context and removed lines in order, including line endings. |
| `ambiguous` | Two or more occurrences, even if one lies at the declared line. Inspect the listed starts and expand the patch context. |
| `missing` | No complete occurrence. Compare the old side of the named hunk with current source. |
| `unanchored` | An insertion with an empty old side. Regenerate with surrounding context. |

An ambiguous hunk includes up to six candidate spans and the line before and after each. Excerpts carry source line numbers and display at most 80 Unicode characters each. `context_omitted` counts unshown previews. `candidates` always lists every matching start. [Example with two candidates](evidence/ambiguity.json)

The whole plan also checks hunk order, non-overlap, and any declared final newline boundary. A `unique` hunk can still belong to a blocked plan. A unique textual match establishes a position, and maintainers should inspect the resulting change for intent. Exit 0 reports `ready` or `written`. Exit 1 reports `blocked` with hunk diagnostics. Exit 2 reports input, patch-format or output errors. Normal reports are JSON on stdout. Argument usage errors go to stderr.

## Supported patches and publication

- One UTF-8, NUL-free source and one ordinary unified file delta. Standard Git `diff --git` and ordinary regular-file `index` headers are accepted. File creation/deletion, mail envelopes, binary deltas, multi-file patches and extended mode/rename metadata are outside the format.
- Matching preserves bytes, including indentation, CRLF payloads and final newlines. GNU-style `\ No newline at end of file` records identify unterminated data. GNU `--suppress-blank-empty` context records count as exact empty lines. Keep the patch's original transport line endings. The source and patch are read into memory.
- All searches use the same source snapshot. Reconstruction copies unchanged spans and interleaves the replacements in patch order. It publishes only after all hunks pass. Publication uses a private temporary file in the output directory and an atomic hard-link creation. Existing files, links and input aliases cause an error. The filesystem must support hard links. The result is private (mode 0600 on this Linux host) and carries reconstructed content only.
- The default run is read-only. Original source bytes and patch bytes are preserved in either mode.

## Demand and comparison

The Yocto Project's 5.2.4 QA guidance shows how ignored context can move an edit to the wrong part of a file while leaving compilable code. Its patch-refresh workflow calls for maintainers to inspect destinations and duplicate changes. This is the practical use case behind the full-context candidate list. Documentation inspected 2026-12-01. [Yocto patch-fuzz QA guidance](https://docs.yoctoproject.org/5.2.4/ref-manual/qa-checks.html#patch-fuzz)

| Comparable work inspected on 2026-12-01 | Capability pursued and present difference |
| --- | --- |
| GNU patch, offset and fuzz reporting. [Diffutils §10.3.3](https://www.gnu.org/s/diffutils/manual/diffutils.pdf#page=55) | Both report offsets. On the example, GNU patch 2.8 with fuzz zero reports +2 and +3. Its second displayed line, 14, includes the earlier insertion. Compass reports all starts on the unchanged source, including duplicates, and requires full context. [Raw comparison](evidence/gnu-patch.txt) |
| Git apply, `--check` and atomic failure. [Git apply manual](https://git-scm.com/docs/git-apply) | Compass offers a check-only default and all-hunk publication for one file. Git also handles whole trees and index state. Compass names every old-side candidate and writes a separate file. |
| Patchutils recountdiff, two-pass count/offset recalculation and the missing-first-context-line limitation. [recountdiff manual](https://manpages.debian.org/trixie/patchutils/recountdiff.1.en.html) | Compass validates header arithmetic and measures actual source shifts. recountdiff emits a repaired diff. Compass emits a plan and optional reconstructed bytes, and asks for a regenerated patch if counts fail. |

## Reproduction and provenance

The source, tests, configuration examples and documentation were created for this project. The examples are original maintenance scenarios. GNU diff 3.10 generated the shipped patch from the two base fixtures. Links above identify external documentation. No third-party source or sample is bundled, and this project adds no separate license grant.

```sh
diff -U1 --label a/maintenance.ini --label b/maintenance.ini fixtures/base.ini fixtures/proposed.ini
patch --dry-run --batch --fuzz=0 fixtures/current.ini fixtures/tune.patch
```

GNU diff exits 1 when it finds differences. These optional comparison tools are unnecessary for normal operation. The recorded runtime is Python 3.12.14 on Linux with standard library only. Test-driven development and verification skills informed the tests and recorded checks. [Iteration history](ROUNDS.md) · [Current test output](evidence/v3-tests.txt) · [Repeated-context search benchmark](evidence/v3-search.json) · [Independent review](REVIEW.md)
