# Independent product, method, visual and blind-play review

Reviewer `rv_visual`. I had no part in authoring these products, fixtures, edition, maps, or evidence images. I opened each of the six actual PNGs and recorded my observations before reading the designs, code, tests or expected output. My first live Silt Stair play also preceded consulting its README, solution tapes or program. The initial notes are in blind.md. I used `git archive COMMIT -- DIRECTORY | tar -x -C /tmp/review-art` to isolate the specified frozen source. All public commands and additional probes below ran against those private copies. The three companion scripts under `scripts/art` take a frozen project directory as their sole argument. The independent checks draw on NumPy, SciPy and FFmpeg. No human participant or physical gemstone/print assessment took place.

## P09

**Four Corners.** Subject `c5da8c5acfc8b6a8d8d66cdf8cfaa092f46c87cf`. On the two 918 × 1188 page images, I could track Treble, Alto, Tenor, Bass and locate their staggered entrances before consulting the music data, from the red annotations for Tenor 5, Bass 6, Treble 7 and Alto 8, plus rests and the changing density. On both pages the legend, syllables and stem/fill distinctions carry most of the information in monochrome. The last simultaneity has four stemless open heads and an explicit four-beat instruction. Actual page size 612 × 792 points. Denser pairs of syllables near tenor bars 5 and 14 and the small octave marking ask for close reading. An additional Gb3/84 edition preserved the legible six-flat signatures on the staves and the movable shape identities.

I examined the key/degree/staff offsets, engraving, rhythm-grid synthesis and MIDI timing. The equivalence checks in `python verify.py` all passed (5). I ran the documented score, audio and MIDI entry points, including a custom pitched tempo and excerpt. `python demo/build.py` reproduced all seven distributed export files byte-for-byte. `python evidence/probe.py` returned all four matches at both entries in both pitch conditions, minimum ratio 38.21. `python evidence/audition.py /tmp/review-art/audition.wav` decoded each full MP3: 40.0 seconds and 882000 samples per channel in the ensemble, 42.5 seconds and 937125 samples per channel in each cued part. The published probe measured ensemble fundamental at 196.154 Hz and treble/alto/tenor/bass entries at 391.972/293.726/196.154/97.909 Hz, at 17.5/20/12.5/15 seconds of the respective practice tracks.

My separate `score_oracle.py PROJECT` decoded the original MP3s to mono float PCM, parsed the authored pitches and lengths independently, located every attack from the four-beat preparation, and compared the strongest FFT frequency in a tapered, release-excluding sample window to the computed equal-tempered note. It checked all 173 attacks. Treble: 43, maximum absolute error 0.328 cents. Alto: 38, 0.363 cents. Tenor: 50, 0.363 cents. Bass: 42, 1.380 cents. The closing four sustained voices contain G and B over the G bass. I explicitly attempted an audio audition of the assembled excerpts. The modality returned “audio content omitted because you do not support audio input.” Pitch, timing, content and cue signals have been measured, but I cannot claim subjective recognition, ease of singing, a human rehearsal or expert ear assessment.

I checked the charter criteria against the original sources. Sacred Harp Australia describes flexible starting pitch and the hollow square in the tradition. State College documents the shape/solmization and printed staff order. LilyPond describes scale-degree head selection, minor styles, and explicitly demonstrates preserving the correspondence under transposition. These comparisons support the chosen notation and practice flow. Their existence does not establish demand for this particular tune or a quality judgment from singers. [Sacred Harp Australia](https://sacredharpaustralia.com/resources/sacred-harp-traditions/) · [State College](https://statecollegesacredharp.com/what-to-expect.html) · [LilyPond §1.4.3](https://lilypond.org/doc/v2.27/Documentation/notation/note-heads)

Frozen SHA-256:

```text
cc1919e24b3eb692b02f1db28adbcdc1962df5867ebefa7ab1671f6a30a6d152  evidence/page-1.png
fe2d092a78c0826da28b80d56142092f204e4670c76ffe6629209e24c4186675  evidence/page-2.png
7545261ab430b14825b60549dab042450495057e31d8894d371b41fbfd4b5296  demo/four-corners.pdf
ce2d9926e59978c9d744a6b51f6c1d9cb785047294b8182a68386ba8a8f0a32a  demo/four-corners.mid
167eeb05c674c549f930b207a73bc2584df813d92cab3161f9eab36a4d841d2a  demo/square.mp3
78970a85c934138e202bf5a2f5aa2a9df8999888180a59130bebb64bd39805c8  demo/treble.mp3
7fb157ab3bb721c80e5056ff262bf330147293167733978027f5f57327e3ab0c  demo/alto.mp3
fd52fd6a5abe48662c9137b568039d8966101dabd576c7634783a255c5155974  demo/tenor.mp3
1343c39d92d2a5e216e20b9ed424ce0908cf83a1bd63a2987f39caf2d4a2d33f  demo/bass.mp3
```

## P10

**Facet Ledger.** Subject `ddd2529743122fb72df07341e69d1fe2b4de6b77`. On the blind 1120 × 792 sheet, I identified the 32-tooth gear, cut numbers, side and angle in each tier, octagonal table and pointed pavilion, finished dimensions, 17.1% yield and 87.42 mm³. The axis labels register which view is mirrored. The key identifies the step range and setting for each tier. To recover the actual index and exact offset of an individual step at the machine I needed the companion HTML schedule, which contains all 25 rows, or the ledger. The independently fitted views are labeled appropriately. The PNG and one-page A4 PDF provide a useful read of the supplied design. No optical or physical cutting result was tested.

I ran `python facet.py proof examples/undercut.json DEST`, `python facet.py verify DEST`, `python facet.py verify evidence/meridian`, `python facet.py compare examples/undercut.json examples/overcut.json` and `python -m unittest discover -s tests -v` (10 passed). The proof retains 25 faces, the low table 17. First changed plane 25, lost labels F017–F024, volume change −29.83701422317651 mm³.

I also loaded the generated HTML into an offline Playwright Chromium session using its single-process mode, disabled all page networking, and printed with CSS-defined A4/landscape and backgrounds. I reopened all four rendered pages as PNGs. The page bounds were 841.92 × 594.96 points. Page 1 contains the diagram; subsequent pages contain F001–F010, F011–F023 and F024–F025 respectively, without clipped rows, and repeat the table headings. This closes the previously unverified browser pagination check for this Chromium renderer.

For an independent geometry check, `geometry_oracle.py PROJECT` computed cutting half-spaces directly from the two designs, solved every nonsingular triple of accumulated planes at each of 50 step boundaries, independently filtered points against all the inequalities and took a SciPy/Qhull convex hull of the resulting unique vertices. No project geometry code was imported. The complete high and low histories had 418 and 410 meetpoint rows respectively, all matching project counts. Across both designs the largest bidirectional vertex-set distance was 8.218802e-12 mm and the worst volume discrepancy 2.446541e-10 mm³ after rounding independent intersections to 11 decimals. Calculated final volumes were 87.41738782907838 and 57.58037360598754 mm³.

Two concrete presentation failures occur on valid inputs. (1) Set `blank_mm` to `[0.001,0.001,0.001]`, `gear` to 32 and `tiers` to `[]`. The valid intact cube has six faces, spans of 0.001 mm and volume 1e-9 mm³. The public CLI prints 0.000000 mm³; the issued diagram prints 0.00 × 0.00 × 0.00 mm and 0.00 mm³ alongside 100.0% yield. Fixed precision also applies to the companion schedule's offsets/volumes on active designs. A reader may mistake representable solids/cuts for zero. (2) With the same valid design and a printable 56-character all-W title, render `inkscape DEST/sheet.svg --export-filename=proof.pdf` and extract with PyMuPDF. Only 48 of 56 W characters fit on the A4 page. Inkscape's printed SVG and independent PDF extraction reproduce the clipping. These issues do not change either shipped example's geometry.

The US Faceters Guild's worked diagram explicitly connects angle, index, overcutting and recutting; Gem Cut Studio pp. 45–46 describes enforcing an intersection or a chosen edge location; GemCad documents proof-cutting, dimensions, indexes and its convex flat-lap scope. The project reproduces a checkable virtual plane history on its own designs. Physical tolerances, material-specific optical response and interactive constraints fall outside these measured results. [USFG](https://usfacetersguild.org/faceting-diagram/simple-brilliance/) · [Gem Cut Studio, pp. 45–46](https://www.gemcutstudio.com/app_download/UserManual_v110.pdf#page=46) · [GemCad](https://www.gemcad.com/gemcad.html)

Frozen SHA-256:

```text
8d93a08c83110b6f40631672e82b8d30da310b57ffac6ec2fe14251bfbcb34ec  evidence/sheet-preview.png
ccf0a6caa1227e6e65d350b2ae970a4ab6a1ff13c7ccefb4e34d988d48261002  evidence/meridian-sheet.pdf
b7cf324f400082c1ec25185cc9bb9615e95b301be69f157c4f6fd21d5539a511  evidence/meridian/design.json
fc908ea56438b8f08515f9a1951798d8e5e0e67a61c7b4b53718994ded6d238e  evidence/meridian/ledger.json
5f0f5a06952035a887552e90edb3a16cb2cdf9f3c8a87e5e20a43aac7e350684  evidence/meridian/meets.csv
86c3ff5f1a2d8b471e2c8b79c5ea899f0535708c6842612c6d8ec82f2bf9acc2  evidence/meridian/print.html
a7919269ecaed0873cef1e9f98248d5642a957d3a5bcff0dbbc58321f02cb9b2  evidence/meridian/sheet.svg
```

## P12

**Echo Conservatory.** Subject `08d29cfe92f43b4630db24a2e5574ee7e6c92275`. On the actual wide Narrows screenshot, I could identify the moth and newt, targets, map coordinates, wall glyphs, ranges and two competing intents. The 39-column monochrome Silt Stair screen still gives both positions, targets and the diminished echo. The final screen clearly states restoration of all seven chambers. The first two images illustrate a forecast rather than an animation, and free preview helped me decide what to commit.

I launched `python3 game.py --room silt` in a real PTY without reading game documentation, code or tapes. My exploratory commands were `look 1`, `pulse 1`, `look 2`, `look wait`, `wait`, `look 1`, `look 2`, `pulse 2`. Those free looks exposed the conflicting effect of a second bell at the first decision and the compass tie near the end. Committed moves brought the pair C1/A4 → B1/A5 → A1/B5 → A1/A5; RESTORED, 0 strikes, 1 beat left. I saved and reloaded the journal in a fresh process and replayed those exact three states. This is one independent agent playthrough with prior exposure to the three screenshots, including the game's middle Silt position. It is not a study with novice human players.

I ran `python game.py --replay evidence/restoration.json`, `python -m unittest -v` (6 passed), `python tools/audit.py`, and `python tools/probe.py`. The full replay required 41 beats, ending G1/C9, no strikes, two remaining beats, seven restored rooms. The exhaustive audit matched its frozen CSV: 18,740 reachable tuples, 60,896 directed transitions, 336 jam transitions. I checked simultaneous senses use one pre-beat state and both wishes commit together, then tested a blocked forecast and acted it in a 69-column run. Both reported M C2 held, N C3 requested C2 but stayed C3. A separate 39-column session tested invalid input, silent waits to loss, undo, restart, preview, restoration and next; the following room was Compass Fern. Both terminal outcomes present a corrective or onward action.

My independent `game_oracle.py PROJECT` read only the authored map data, used SciPy sparse shortest-path distances, chose simultaneous moves with directed compass tie priority and solved by counting reachable histories one full beat layer at a time. From threshold through canopy, independently calculated (minimum beats, count of shortest tapes) were (1,1), (3,2), (6,1), (7,2), (8,3), (7,2), (9,8). This corroborates the public playability results and optimums. The fixed positions and seven authored puzzles do not establish general difficulty or player enjoyment.

Minor issues: the valid one-room public replay ends `1 rooms in journal` and the first room's one-beat hint uses `1 beats to restore`. Piped `--plain` input appends the next screen title to the input prompt in captured output (42 columns with COLUMNS=39), because redirected input lacks terminal echo; interactive PTY command entry is unaffected. Reproduce with `COLUMNS=39 python game.py --plain --room silt` receiving lines `look 1` and `quit` over stdin. This reduces readability of a captured text transcript.

I opened the original three comparison pages. Subset's developer-published description identifies telegraphed attacks, Hempuli's page describes visible, manipulable/composable rules, and PuzzleScript specifies a movement stage after initial rules followed by optional late rules. The project's free preview and explicit frozen-state resolution meet the cited design comparisons within its own fixed ecology. [Subset](https://store.steampowered.com/app/590380/Into_the_Breach/) · [Hempuli](https://hempuli.itch.io/baba) · [PuzzleScript](https://www.puzzlescript.net/Documentation/rules101.html)

Frozen SHA-256:

```text
15fc1bd19748c12e4543a8d3fbcba6a63faeea8bc6174fcb75442932dfb45c01  evidence/field-forecast.png
8d84ae7d0bc84e8a3468e766de593d1b410ff8b5c7771f615c7a965e1d483801  evidence/pocket-echo.png
482f0f9687ee05be471af45dfb9792fa3e7a4f63a1ac94478a2a9092508f4643  evidence/canopy-restored.png
96038129cc274306359c606d3458b2f63367523df15418dda321d53e18c7aa2e  evidence/restoration.json
```
