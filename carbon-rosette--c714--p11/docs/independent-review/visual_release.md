# P11 · Carbon Rosette

## Blind visual assessment

Seen before reading any source, author notes, tests or reviewer brief. Moth hour reads as a deliberate radial composition: leaf-like cuts change from coral near the centre to gold at the perimeter, with dark facets giving the repeats a physical axis. Tidal comb has a distinct open rhythm, skewed joins and several cuts that run off the sheet. The captions and metadata give both images the proportions of numbered print plates. One incision connects the folded packet, the unfolded pattern and six face-level slices by marking one cut in red throughout. The two partial strikes are particularly convincing; their changing exposed areas correspond to different contours. The chosen slit is hard to locate on the full-sheet view at small scale, and the binary face codes lack an on-plate key. A still image cannot establish whether arbitrary source holes are traceable or whether these plates reflect computed folds.

## Release decision

**Pass at 0da87be38e7495130b42a6cb8e27ce3ba0ae632b.** Independent reviewer `/root/visual_release`. I did not design, implement or repair this project. I wrote the opening assessment from three frozen images before reading the score, implementation or author reports. I inspected and exercised disposable copies of both versions. Environment was Linux, Python 3.12.14, Inkscape 1.4 and GEOS 3.13.1 through OSGeo/OGR.

## Render finding and independent retest

**Medium, fixed.** On `80d26efdc719567c06878937f50111be28d42afe`, legal misses could put unrelated geometry in the fold-sequence diagram. With zero folds, select punch one and use `[["diamond",0,0,20,20,0],["diamond",0,192,150,56,0]]`. Render with `python press.py score.json out`. Compare its witness to the same score with the second punch removed. The selected die and single source fragment are identical, but the unselected off-sheet die drew a large spurious outline above the packet. At 800 px, the pixel difference bounding box was (112,263) to (322,343), entirely outside the packet panel. The expected behavior is for the diagram's marks to stay inside their panel while a deliberately selected miss can still be shown.

At the replacement, regenerated both controls, rasterized each with `inkscape out/witness.svg --export-width=800 --export-filename=proof.png`, and compared RGB channels with Pillow. The bounding box was empty: no pixel differed anywhere. I compared both snapshots: the renderer, iteration record, and two corresponding witness SVGs and PNGs changed. I re-rendered all six final SVGs and visually inspected the resulting impressions, keys and witnesses. The packet still shows the selected punch, while the fold diagrams and source views remain legible.

## Acceptance evidence

- Ran `python tests/spike.py` and `python -m unittest discover -s tests -v` on both versions. All eight unit and CLI tests passed at both commits. The tests cover an exact diagonal half-die, an outside centre clipping a tip, a complete miss, deterministic exports, a changed selected punch and rejection of an invalid selection before replacing an edition.
- Generated both complete editions using `python press.py scores/moth-hour.json proof/moth-hour` and `python press.py scores/tidal-comb.json proof/tidal-comb --follow 14` at each revision. The four named files per score were byte-identical to that revision’s edition. Moth hour has 16 faces and 256 fragments. Tidal comb has eight faces and 217 fragments. Reopening all six replacement SVGs with Inkscape produced printable raster proofs, including both source keys.
- Independently rebuilt every die footprint from the score definitions and used GEOS polygon intersections to check every punch/face pairing against the exported trace. Exactly 256 and 217 positive-area intersections matched respectively. Maximum absolute discrepancy from the rounded recorded area fraction was 0.00000045 and 0.00000052. Independently forwarded every recorded source vertex through each specified directed fold. All 12,032 Moth hour and 9,344 Tidal comb vertices reached their recorded folded positions within 0.00000125 sheet units. The geometric union of source faces was 40,000 square units for each edition. The final traces matched those originally checked byte-for-byte.
- The Tidal comb witness correctly reports six hits for punch fourteen. Two preserve 20.6% and 68.6% of the nib and four preserve the complete shape. The key explains that 0 stays and 1 turns over. The Moth witness discloses eight diagram samples from its sixteen intersections. The geometry trace contains all sixteen.

## Remaining limits

The red highlighted slit is easiest to see at print size or with vector zoom. The final suite has eight tests; the off-panel rendering regression is captured by this independent two-score raster check. Physical folding, printed color matching, accessibility-user testing and audience demand were outside this review. The model’s zero-thickness and full-straight-fold assumptions are documented.
