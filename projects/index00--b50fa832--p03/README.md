# Index00

Index00 lets an audio archivist answer two handover questions. Which file and samples belong to a track's pregap? Can the listening copies reassemble into the same disc PCM? It reads a local CUE sheet and stereo WAVE files, writes a source-to-export span ledger, and checks both sample values and index locations. All processing is offline and the original files are opened read-only.

[Hear the original 1.4-second stereo sound-check](examples/sound-check.wav) · [Inspect its two-file allocation](evidence/v1-ledger.json) · [See the equivalent-layout comparison](evidence/v1-layout-comparison.json)

## Export a disc and check the handover

Use Python 3.10 or newer. There are no package dependencies. From this project's directory on Linux/macOS, run the following with a new temporary directory.

```sh
demo=$(mktemp -d)
python3 examples/make_demo.py "$demo/inputs"
python3 index00.py ledger "$demo/inputs/split.cue" --policy previous
python3 index00.py export "$demo/inputs/split.cue" "$demo/delivery" --policy previous
python3 index00.py verify "$demo/inputs/split.cue" "$demo/delivery"
python3 index00.py rebuild "$demo/delivery" "$demo/rebuilt.wav"
python3 index00.py compare "$demo/inputs/image.cue" "$demo/inputs/split.cue"
python3 index00.py export "$demo/inputs/image.cue" "$demo/separate" --policy separate
python3 index00.py compare-deliveries "$demo/delivery" "$demo/separate"
```

For your own collection, substitute the path to your CUE. Export and rebuild require new output paths in existing parent directories. Each delivery contains playable WAVE files and a UTF-8 `manifest.json`. A recipient can run `rebuild` with just that directory. It streams its files in disc order, checks their PCM hashes and the complete disc hash, then publishes the new WAVE. Keep a trusted copy of the manifest or verify the delivery again with the source CUE. Hashes identify PCM and do not authenticate the sender.

The demonstration places a short, higher-pitched stereo cue between two dyads. Under the previous-track policy the cue plays at the end of track 01. Under the next-track policy it opens track 02. Under the separate policy it gets its own playable file. The same 61,753 PCM frames survive in every case. The supplied single image in `examples/` is immediately usable. The generator creates the corresponding split files. It writes its named demo files in the chosen directory, so use a fresh demo folder.

| Disc frames, end excluded | Track / index | Physical source | Previous-policy output |
| --- | --- | --- | --- |
| 0–23,520 | 01 / 01 | side A.wav from 0 | track-01.wav from 0 |
| 23,520–28,812 | 02 / 00 | side A.wav from 23,520 | track-01.wav from 23,520 |
| 28,812–61,753 | 02 / 01 | side B.wav from 0 | track-02.wav from 0 |

## Read the evidence

A CUE sector contains 588 stereo PCM frames (1/75 second). A frame contains the left and right signed 16-bit samples, four little-endian bytes total. All JSON positions are zero-based frame offsets. A span occupies `[start, start + frames)`. CUE index times resolve against the FILE active at that INDEX line. A TRACK instruction can therefore open under one FILE and have INDEX 01 under a different FILE.

A recorded pregap begins at an explicit INDEX 00 and continues until INDEX 01, including source file boundaries. A PREGAP contributes generated zeroes before the track's first index. Its `source` and `source_start` fields are null. When both appear, the declared gap precedes the recorded gap. No implicit two-second lead-in is added. `program` holds the PCM following INDEX 01. The three export policies all preserve the complete normalized timeline.

| Policy | Recorded and declared pregaps | First track's gap |
| --- | --- | --- |
| `previous` (default) | Attached to the preceding track | Separate `lead-in.wav` |
| `next` | Attached to the indexed track | Opens track 01 |
| `separate` | A `pregap-NN.wav` file per track with a nonempty gap | `pregap-01.wav` |

Use `compare LEFT.cue RIGHT.cue` when a producer sends a different physical layout. The report aligns the union of both sides' span endpoints and records the source and local position on each side. The three criteria are exact PCM equality, track/role equality and equal track/index positions. A source filename change alone preserves equivalence. A recorded silent gap compared with declared silence can produce equal audio and a different attribution or index table. Different PCM includes the first differing disc frame, channel, signed sample values, and each side's file-local location. A longer tail gets a separate interval. Exit codes are 0 for success/equivalence, 1 for valid, different CUE layouts, and 2 for invalid input or failed delivery verification.

`verify` checks all ledger fields against fresh parsing of the original, every output's decoded PCM against its source spans, then all PCM hashes. WAVE ancillary metadata and headers are outside the PCM hash. Export creates ordinary WAVE/PCM headers. The original RIFF layouts, tags and CUE text are retained separately by the archivist.

## Audit two received directories

`compare-deliveries LEFT RIGHT` needs only the two exported directories. It validates each manifest, its directory inventory, the individual output hashes and the complete reconstructed PCM hash before comparing the two timelines. Each interval identifies the physical output and local playback position on both sides, along with the source name and position declared in the receipt. Source filenames in this mode are archival claims. Run `verify` with the original CUE and media to check them independently.

An equivalent disc can play differently when a listener opens a single track. In the demo above, the nine-sector recorded gap begins at disc frame 23,520. Its 5,292 frames move from `track-01.wav` frame 23,520 to `pregap-02.wav` frame zero. `delivery.relocated_frames_in_common_extent` counts frames whose receiving filename or local position differs. The `intervals` array identifies those frames. A different policy alone does not change disc equivalence. Recorded and generated silence remain separately attributable. An exit status of 1 accompanies a valid comparison with differing audio, marks or ownership. A damaged package exits 2 with the reason on stderr.

Every handoff directory must be flat. Its expected WAVE filenames and frame counts follow from its indices, source lengths, declared gaps and allocation policy. JSON booleans and fractional numbers are rejected in integer fields. Duplicate JSON keys are rejected. Additional regular sidecars with the extensions `.txt`, `.md`, `.json`, `.csv`, `.log`, `.sha256`, `.jpg`, `.jpeg` or `.png` are allowed, with case-insensitive extensions. A sidecar carrying a WAVE header is rejected. Symlinks, nested directories, other extensions and surplus tracks fail the inventory check. Sidecar contents are outside the receipt's hashes. Write a rebuilt full-disc WAV outside the checked package.

## Accepted ingest profile

- Single or multiple little-endian RIFF WAVE source files, format code 1, 44,100 Hz, stereo signed 16-bit PCM. Ancillary chunks are skipped with RIFF padding respected. Each intermediate source must end on a CD-sector boundary. A final partial sector is preserved to its last complete stereo frame.
- Sequential TRACK 01–99 AUDIO, INDEX 01 required for every track, optional explicit INDEX 00, optional PREGAP. The first actual mark must be at zero. Index positions must strictly increase on the concatenated source timeline. For a hidden first-track recording, put INDEX 00 at zero and INDEX 01 at the program start.
- Paths may be quoted and use either common path separator. The CLI confines source references to the cue directory tree, requires unique source paths and checks RIFF chunk extents before starting. The default text encoding is UTF-8 including BOM. Use e.g. `python3 index00.py --encoding cp1252 ledger disc.cue` for a known legacy encoding.
- TITLE, PERFORMER, SONGWRITER, REM, ISRC, CATALOG and CDTEXTFILE are annotations. Other directives, including INDEX 02+, FLAGS and POSTGAP, are rejected with location where possible. Decode FLAC separately to matching PCM first. No offset search, disc database query, de-emphasis, implicit sector padding, resampling or rounding is performed. Files with CD-Text/RIFF metadata require separate custodial retention. The strict RIFF profile excludes RF64, WAVE_FORMAT_EXTENSIBLE and generated WAVE outputs above the classic RIFF size limit.

## Source context and related tools

- A Popamp user documented EAC's “gaps appended” layout, with the FILE line between track 02's INDEX 00 and 01. The player chose the previous file for the program. That specific input structure motivated the two-file fixture, whose titles, tones and shorter durations are original. EAC documents choosing the previous track, current track, or discarding a gap, and notes uncertainty in physical gap detection. Index00 works with the supplied marks. [Popamp issue 74](https://github.com/popamp/popamp/issues/74) · [EAC gap technology](https://www.exactaudiocopy.org/gap-technology/)
- CUETools converts many lossless formats and CUE layouts and can check AccurateRip. Index00 gives a two-delivery local PCM comparison with per-span provenance and a rebuildable manifest. [CUETools feature documentation](https://cue.tools/wiki/CUETools)
- wavcmp estimates a relative offset between two files by comparing sample differences. Index00 preserves the declared clock and reports the exact differing sample on that clock. [wavcmp](https://github.com/zholos/wavcmp)
- pysplitcue wraps shntool and cuetools for track splitting, including encoding options. Its project was archived in 2024. Here a recipient can verify the exported copy against the supplied physical layout. [pysplitcue](https://github.com/jeanslack/pysplitcue)

The implementation uses the Python standard library. No code or music was imported from these projects. The sound-check and its generator are original deterministic fixtures made for this project. The two-file example represents the published EAC workflow, and is not a CD rip. A second optional integration run uses installed Freedesktop “front left” and “front right” spoken channel recordings, with a constructed pair of CUE layouts. It converts to CD PCM using FFmpeg, trims the first recording to a sector boundary, and compares and rebuilds across a three-sector recorded gap. The upstream Ogg files and converted voice audio are not redistributed. See `evidence/v1-real-audio.txt` for the input hashes and result. [freedesktop.org sound theme](https://freedesktop.org/wiki/Specifications/sound-theme-spec/) · [Debian package and copyright](https://packages.debian.org/trixie/sound-theme-freedesktop)

## Reproduce the checks

```sh
python3 spike/probe.py
python3 -m unittest -v
# Optional, requires FFmpeg, POSIX shell, and Debian sound-theme-freedesktop.
work=$(mktemp -d)
sh evidence/real-audio-check.sh "$work/voice"
# All three policies, original sources removed before comparison and reconstruction.
# Requires FFplay in addition to FFmpeg and the Freedesktop theme.
python3 evidence/compare-handoffs.py
# Optional independent PCM decoder, should print the manifest's disc PCM digest.
ffmpeg -nostdin -v error -i examples/sound-check.wav -f hash -hash sha256 -
```

Checks include the cross-FILE layout and partial sector tail, each ownership policy, first-track lead-in, identical zeroes with unequal provenance, misplaced index, right-channel mutation, damaged deliveries, malformed input, and 24 deterministic randomized boundaries. The baseline stage and executed CLI/test results are retained in `ITERATIONS.md` and `evidence/`. FFmpeg independently decoded the preview and ffplay rendered the complete rebuild to an SDL dummy sink; physical speaker audition was outside this headless run.
