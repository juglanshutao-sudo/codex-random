# Reed Atlas · independent print and performance review

Participant P12 (/root/p12), independent reviewer. P06 author owns remediation. Pinned tree 3c20eeb884e8e6c16c1709cc9077ffa9717085af. Python 3.12.14. Source trees for this review and the P02/P03 replays were recovered in /tmp/p12check with git ls-tree -r REV PROJECT followed by git cat-file blob OBJECT for each path. All test output went outside the project.

## First reading

Opened the supplied 794×1123 Estuary Steps page image before examining source. Bar 1 read D six closed, E lowest open, F sharp lowest two open, A top two closed. In bar 2 the upper D has a plus and its top hole is open. The final D and rest cover equal lengths. The legend locates the mouthpiece and distinguishes open/closed holes. The thin, pale mid-bar dotted guide is hard to find when it falls behind a column. In bar 2 the shortest hold follows a dotted B. I could read the relative lengths, but had to count back from the bar width to locate the eighth-note pulse. A small regularly spaced pulse ruler or a printed broken-rhythm count in this example would help. This is one agent reading a print proof, without a player session.

## Replay

From the pinned P06 directory ran the following.

```sh
python3 reed_atlas.py compile examples/estuary.abc /tmp/p12check/estuary
python3 reed_atlas.py check examples/estuary.abc /tmp/p12check/estuary
cmp /tmp/p12check/estuary/performance.mid examples/estuary/performance.mid
cmp /tmp/p12check/estuary/sheet-01.svg examples/estuary/sheet-01.svg
python3 -m unittest discover -s tests -v
sed 's/B>AB/[BA]AB/' examples/estuary.abc > /tmp/p12check/bad.abc
python3 reed_atlas.py compile /tmp/p12check/bad.abc /tmp/p12check/bad-dest
inkscape /tmp/p12check/estuary/sheet-01.svg --export-type=pdf --export-filename=/tmp/p12check/page.pdf
pdfinfo /tmp/p12check/page.pdf
```

Compile and check reported eight bars. Both byte compares passed. Seven tests passed. The malformed chord exited 2 at line 7 column 11 and left no destination. Inkscape exported a single 595.276 × 841.890 pt A4 page. Font cache warnings from the read-only home did not prevent export. Physical printer output remains unmeasured.

## Timing retest

Decoded the actual MIDI track by reading variable-length deltas and accumulating ticks, independently of the project imports. Header PPQN is 480, tempo is 588235 µs/quarter and there are 31 note-ons. The first four (tick,pitch) pairs are (0,74), (480,76), (720,78), (1200,81). Bar 2 starts at 1440 with 83, then 1800 with 81, 1920 with 83, and 2160 with 86. The broken pair therefore splits 360/120 ticks. The final note-off is tick 10800, and end-of-track is 11520, giving the printed dotted-quarter final rest. These timings confirm the underlying engraved durations even where the count requires effort. Recommendation remains open for author review.
