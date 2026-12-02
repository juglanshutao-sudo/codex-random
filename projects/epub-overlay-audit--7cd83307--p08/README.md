# Readalong Atlas

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

给有声 EPUB 的制作编辑。输入本地 EPUB，取得按书脊顺序排列的逐句记录，找到每一段录音对应的正文、被重复朗读的词和遗漏的文字。输出保留 SMIL 段号、原始链接、XHTML 元素位置和音频起止时间，方便修改源文件后重新核对。

## Audit a publication

Use Python 3.9+ from this directory. The default audit uses only the standard library and reads archive members in place. An optional FFprobe pass measures the embedded recordings.

```sh
python3 atlas.py examples/river.epub -o river-atlas.json
python3 atlas.py examples/river-broken.epub -o repair-list.json
```

The first example contains a nine-second spoken English track. Three passages across two chapters cover five eligible runs. The second example adds a missing anchor, a reversed clip, a repeated word, an audio rewind, a reading-order reversal and an unmarked paragraph. It exits 1 and still writes a complete report. [Clean export](evidence/river.json) · [Editorial findings](evidence/river-broken.json)

## Locate a repair

In the broken export, the `repeated-text` diagnostic points to `EPUB/timing/one.smil:par[3]`. Its first-chapter run index 2 contains “rose”. Passage 1 targets the whole paragraph, which already includes this word. Passage 3 targets the inline emphasis independently and also has its clip end before its start. Fix the source timing and decide which target should own the word. A separate `unmapped-text` diagnostic points to run 4, “Unmarked bank.” Check whether that omission was intentional.

- `chapters[].passages` preserves overlay order. `text_src`, `dom`, `phrase` and the half-open `run_range` identify what should be highlighted. Local audio rows carry the packaged asset and original clocks alongside decimal seconds.
- `chapters[].runs` supplies zero-based run indices and DOM locators. `targeted_by` includes all resolved targets. `recorded_by` requires an existing local member with one matching manifest declaration and usable clip syntax. Supported declarations are audio/mpeg, audio/mp4 and audio/ogg with codecs=opus. A measurement run also requires a decodable stream of the declared type and an interval within its measured extent. A TTS-only passage contributes to targeted coverage. An open-ended recording can contribute to recorded coverage.
- A run is a nonblank XML text or tail node or an image's nonblank alt attribute. Runs are meaningful for pinpointing repairs. Their count depends on markup. An ancestor target includes its eligible descendants. A child's following text belongs to its parent. Hidden and aria-hidden subtrees, head, script, style, template, noscript, audio/video fallback and ruby annotations are excluded. Coverage gaps and intentional repetition are editorial warnings.
- `duration_s` is null when any passage lacks a known duration, including text-to-speech and, in the default mode, an omitted clip end. `known_clip_sum_s` preserves the subtotal. The comparison tolerance for declared durations is one millisecond. The program checks the preceding clip on each reused asset across chapter boundaries.

With no `-o`, JSON goes to stdout. A short summary goes to stderr. Exit 0 means no review warnings or errors, 1 means the report contains findings, and 2 means the tool could not read the package or write the report. A damaged ZIP or missing package document preserves an existing output file.

## Check the actual recordings

```sh
python3 -B atlas.py examples/river.epub --probe-audio -o measured.json
```

With FFprobe on PATH, this mode decodes the first audio stream of each unique referenced local asset once. Each measurement includes its codec, sample rate, decoded samples, stream duration and measured extent. The extent uses the shorter of decoded sample duration and a positive reported stream duration. It resolves an omitted clip end and catches references beyond the available audio. A clip start must be strictly inside the stream. Explicit ends allow one millisecond of rounding. Failed measurements remain visible in the JSON and contribute zero recorded coverage. The process temporarily copies one media member at a time and uses local files only. Audio decoding can take longer than scanning the metadata.

The W3C navigation book has two independently recorded chapters. Removing the final clip end changes the default duration to unknown. With measurement, the book totals 36.266163265 seconds. Changing that end to nine seconds makes the stored sum 38.218 seconds, but measurement identifies the overrun and leaves the total unknown. Replacing the second track with prose while retaining its MP3 declaration invalidates both clips in that chapter. [Trial readback](evidence/w3c-trials.json)

To reproduce the independent comparison, use a local checkout of w3c/epub-tests at commit `37a569fc3748cb42d6b0013ff113385422267699`. The script accepts its source directory or a packed EPUB with the same members and checks their combined digest before running the four cases.

```sh
python3 -B checks/w3c_trials.py /path/to/epub-tests/tests/mol-navigation
```

## Scope

The tool reads the first rootfile and its XHTML spine documents, including non-linear items with their `linear` flags. EPUB CFI, foreign spine documents, CSS-computed visibility, scripted content, remote audio playback and matching spoken words to text need separate review. In default mode, known durations come from clip metadata. The optional pass measures stream extent. Reading-system playback and accessibility certification require separate assessment.

## Reproduce

```sh
python3 -B checks/v0_subtree.py
python3 -B examples/build.py
python3 -B checks/test_atlas.py
```

The builder uses the included original voice track and fixed ZIP timestamps. The track contains three three-second slots voiced by FFmpeg's Flite SLT engine. The tests invoke the CLI and reopen the resulting JSON. [Release checks](evidence/v3-checks.txt) · [Sources](REFERENCES.md) · [Development record](VERSIONS.md)
