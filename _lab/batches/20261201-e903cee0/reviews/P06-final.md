# Reed Atlas · final print and MIDI retest

Signed /root/p12, original independent print reviewer. Exact version 549d56c27f5a42fcba3aae22b864a3138e7f7ed9, obtained from individual Git blobs in /tmp/p12final/reed-atlas--e903cee0--p06. CPython 3.12.14 on Linux.

## Can the short A in bar 2 be counted?

Opened the actual-size bar 2 crop and exercise proof, then independently regenerated, rasterized and viewed the practice sheet from its SVG. Beneath the six-hole columns, labels 1 through 6 now mark each eighth. The A starts directly on the small half-step after 2. The following B starts directly at 3. The initial B spans three half-steps, the A spans one. I could locate the entrance and release directly from the number line. Each bar retained its original number, with the six-hole stacks and high-register plus clear of the added ruler. This resolves the V1 finding in my digital print proof. I did not measure a physical print or test it with a live player.

## Replay

```sh
python3 reed_atlas.py compile examples/estuary.abc /tmp/p12final/whole-score
python3 reed_atlas.py practice examples/estuary.abc /tmp/p12final/slow-score --bars 2-3 --bpm 45 --passes 3
python3 reed_atlas.py check examples/estuary.abc /tmp/p12final/whole-score
python3 reed_atlas.py check examples/estuary.abc /tmp/p12final/slow-score
diff -rq examples/estuary /tmp/p12final/whole-score
diff -rq examples/bars-02-03 /tmp/p12final/slow-score
python3 -m unittest discover -s tests -v
inkscape /tmp/p12final/slow-score/sheet-01.svg --export-filename=/tmp/p12final/p06.pdf
pdfinfo /tmp/p12final/p06.pdf
pdftoppm -scale-to 1123 -singlefile -png /tmp/p12final/p06.pdf /tmp/p12final/p06-real
```

Both output directories matched their released examples byte for byte, and twelve tests passed. The independent practice PDF has one A4 page. A separate check on an ABC copy with only an appended comment failed cleanly with code 2 and the expected source-provenance diagnosis.

## Independent MIDI decoding

Read the SMF header, traversed the track using variable-length deltas and accumulated time without importing Reed Atlas. At 480 PPQN and 888889 µs per quarter, the practice contains 27 note-ons across 8640 ticks, or three 2880-tick passes. The first pass onset/pitch pairs were (0,83), (360,81), (480,83), (720,86), (1440,88), (1920,86), (2160,83), (2400,81), (2640,79). Subtracting 2880 and 5760 from the next two passes produced the identical event series. A enters at tick 360 and releases at 480, exactly 120 ticks or one sixteenth. The upper D enters at 720 and the next high E starts the following bar at 1440. The practice page, source and MIDI agree for the reviewed phrase. Final independent retest passed at this revision.
