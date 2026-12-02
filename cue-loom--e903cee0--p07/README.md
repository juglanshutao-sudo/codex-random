# Cue Loom

Retiming an approved subtitle file for a revised cut often starts with a few moments the editor can identify on both timelines. Give Cue Loom those pairs in milliseconds and it maps every cue boundary onto the new cut. Preview shows the exact mapped time, the integer written to SubRip and any intervals needing attention. A successful export preserves all bytes outside the two timestamps on each timing line.

## Try the two-clap scene

Run from this directory with Python 3.10 or newer. No packages, accounts, media files or network access are required.

~~~sh
python cue_loom.py examples/rough-cut.srt examples/claps.csv --dry-run
python cue_loom.py examples/rough-cut.srt examples/claps.csv --output final-cut.srt > final-audit.json
python -m unittest discover -s tests -v
~~~

Choose a new output filename each time. Shell redirection opens its destination before running the program, so choose a separate audit filename as well. The export reopens and checks a staged SRT before publishing it to the chosen name. Output publication uses a local filesystem supporting hard links. Preview writes only to stdout.

| Source ms | Target ms | Observed sync point |
| ---: | ---: | --- |
| 500 | 500 | Reel mark |
| 2,000 | 2,600 | Second clap |
| 4,000 | 3,800 | Lights out |

Cue 021 runs from 1,500 to 2,500 ms on the original and crosses the second clap. Its endpoints use different segments and land at 1,900 and 2,900 ms. Cue 022 stays inside it from 2,600 to 2,708 ms. The audit identifies that overlap using one-based file positions 2 and 3. The source's multiline Chinese/English caption, italics and leading zeros in its identifier survive export. [Original](examples/rough-cut.srt) · [Anchor CSV](examples/claps.csv) · [Retimed SRT](evidence/final-cut.srt) · [Audit](evidence/export.json) · [Independent FFmpeg readback](evidence/ffprobe.json)

## Build a map

Create a UTF-8 CSV with the exact header `source_ms,target_ms`. Use one pair of nonnegative integers per row, with both columns strictly increasing in file order. One anchor applies a constant offset everywhere. Between consecutive anchors the mapping is linear. Before the first and after the last anchor it continues at unit speed with the nearest anchor's offset. This avoids carrying a local stretch into an unmarked scene.

Each boundary is mapped as a rational number. Round once to the nearest millisecond, with half ties going to the later millisecond. An anchor remains exact. In the JSON, `exact_ms` is a rational string and `target_ms` is the final integer. The audit uses `cue` for the 1-based file position and `srt_index` for the subtitle’s original identifier. A SHA-256 digest identifies each file.

## Diagnose a compressed scene

~~~sh
python cue_loom.py examples/compressed.srt examples/compression.csv --dry-run
~~~

The second cue maps from 3/2 to 7/4 ms. Both round to 2 ms, so the command exits with status 3 and the JSON names the collapsed cue. Move anchors to restore duration if the cue still belongs in the cut. [Blocked audit](evidence/blocked.json)

| Audit finding | Interpretation and outcome |
| --- | --- |
| before_zero | A mapped cue begins before time zero. Export is blocked. |
| collapsed | A positive source duration rounded to zero. Export is blocked. |
| rounded_boundaries_coincide | Distinct source times quantize to the same millisecond. The audit gives those times. This can close a short gap. |
| overlap | A positive-duration cue intersects earlier intervals on the target timeline. Simultaneous speech can be intentional. Each row gives the exact number of prior active cues and one witness. End-to-start contact is allowed. |

A strictly increasing continuous map followed by monotone rounding cannot reverse endpoints or create a positive overlap from a positive source gap. It can collapse endpoints or eliminate an existing overlap. Warnings about surviving overlaps allow export. Exit 0 means ready/exported, 2 means invalid input or an I/O error (stderr), and 3 means valid inputs produced blocked timings (JSON on stdout).

## Format and editorial scope

Input is UTF-8 SRT with optional BOM, numeric identifiers, nonempty multiline payloads, and blank lines between cues. Hours use at least two digits, minutes and seconds use two, and milliseconds use a comma followed by three digits. Arrow separators require spaces or tabs on each side. The byte-preserving parser accepts mixed CRLF, LF or CR, inline markup and missing final newlines. File order and duplicate identifiers are preserved. A numeric text line immediately followed by a timing line is ambiguous with a missing block separator and is rejected. Timing-line positioning extensions, empty payloads, alternate encodings and nonpositive source durations are outside this version's parser.

The editor supplies correspondence and reviews the retimed captions against the actual video. Matching story moments must retain their order. An inserted clip can be bridged between bracketing anchors when no caption belongs in the gap. A cue across that bridge stretches. Deleted dialogue, reordered scenes, discontinuous jumps, frame-level changes to phrasing and text revisions need editorial decisions outside this utility.

[Prior tools and demand evidence](docs/references.md) · [V0 arithmetic probe](docs/iterations/v0.md) · [V1 walkthrough and checks](docs/iterations/v1.md)

## Check a revised cut against independent observations

Set aside several sync moments when making the anchor map. Record these separately in a second CSV with the same header and call `--checks`. The audit reports where each observation falls, its signed error (rounded prediction minus observed target), the largest absolute error and its source time. A positive error places a moment late. The check times must differ from every fitted source anchor. With no tolerance the report is informational. With `--max-error-ms N`, any absolute error above N blocks export and exits 3.

~~~sh
python cue_loom.py examples/rough-cut.srt examples/claps.csv --checks examples/checks.csv --max-error-ms 20 --dry-run
python cue_loom.py examples/rough-cut.srt examples/refined-claps.csv --checks examples/checks.csv --max-error-ms 20 --output checked-cut.srt > checked-audit.json
~~~

In the scripted fixture, the original three anchors miss two withheld marks by 75 and 40 ms. Adding different fitting marks at source 1000 and 3000 ms aligns all four check observations exactly. The original SRT still supplies every character and cue identifier. A pass establishes agreement at the sampled observations; the editor chooses their coverage and measures correspondence in the media. [Before](evidence/checks-before.json) · [After](evidence/checks-after.json) · [Verified SRT](evidence/refined-cut.srt) · [V3 validation](docs/iterations/v3.md)

Files with an embedded NUL are rejected with its original byte offset. [V2 downstream compatibility repair](docs/iterations/v2.md)
