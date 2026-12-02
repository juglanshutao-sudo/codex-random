# Independent reinspection of participatory and visual projects

Reviewer `rv_visual`, the independent reviewer of the preceding edition. Subject for all three sections is commit `6508137260ea2da32ac4736f058e00f24356a547`. I archived its three tracked directories into a new private root, `/tmp/review-art-final`, without modifying the repository. I opened both revised score images, the revised main cut sheet, schedule image and boundary-case sheet before reading the diffs, docs or author tests. The behavioral challenge script `scripts/art/revised_checks.py ARCHIVE_ROOT` uses only public CLIs and independently derived targets. The three earlier independent oracles run on these same project directories.

## P09

**Pass for score legibility, reproducible exports and functional electronic rehearsal. Subjective listening and human singing remain unverified.** On the actual two sheets, tenor bar 5 now clearly separates “sol” from “la,” and bar 14 separates “la” from “sol.” The octave 8 is discernible below the clef on both systems. Reading the printed PDF text boxes with `python evidence/spacing.py PDF` independently confirmed 3.56 → 9.38 pt clearance for each originally flagged pair and 7.5 → 11 pt for the octave 8. The shared note columns and four entrance markings remain aligned. I checked both the V1 PDF from c5da8c5 and the changed PDF.

I ran `python verify.py` (8 passed), `python evidence/exchange.py`, and `python demo/build.py`. The regenerated PDF and shipped sixth MP3 matched their frozen hashes. The supplied G-major alto exchange decodes to 756000 stereo frames, 34.285714 s, with the guided and missing-part entries at 11.428571 and 28.571429 s. The isolated answer from the two decoded passes yields pitches 62,64,66,69,67,66,62 MIDI, maximum absolute measured error 0.36 cents. The earlier independent all-attack MP3 check still finds 173 attacks and a worst-case error of 1.380 cents across all named parts.

I used the new public workflow to create a different singer's exchange, `python four_corners.py rehearse bass.wav --part bass --from-bar 5 --to-bar 9 --tonic F3 --bpm 84 --cycles 3`. The resulting 102.857143 s stereo PCM file had six passes of 378000 frames each. All three cycles matched sample-for-sample. Differencing the guided and open passes isolated the selected bass and entry cues. The four-beat preparations themselves were identical. The independent FFT on the seven sounded notes gave 87.310, 97.993, 110.021, 130.797, 116.582, 110.021 and 87.310 Hz. This matches F2, G2, A2, C3, B♭2, A2, F2 through the transposed answer. I submitted adjacent guided/open excerpts from the shipped audio for auditory assessment. The audio modality again reported that audio input is unsupported. My musical assessment is confined to the readable scores, independently measured audio and the rehearsal workflow.

| Artifact | Frozen SHA-256 |
|---|---|
| evidence/page-1.png | 05d0951bf5355240d846a83618e794a7aecb0862cfbe7f1e3269804e3a16d4ce |
| evidence/page-2.png | 581f11402d1c06fe4c8214557bb6ce5492651a60204ead1ef43ad4a2302b4ea1 |
| demo/four-corners.pdf | 16c3dae1b5c19125bb283b7abe4132793e4833374b5ba3d03a5291ff17d7382b |
| demo/alto-exchange.mp3 | 7b7a4145f8c6c5646c6d01f66cad9b0aab847e9df9e9420ff5fcbfd217c18301 |

## P10

**Pass. Both reported boundary failures are corrected, and live meetpoint locking produced analytically correct cuts.** The revised main sheet now includes the 32-tooth gear, complete indices and signed offsets in the cut key for this example. The schedule's rows associate the face number with full machine settings and outcomes. In the tiny proof render I could read the positive dimensions and volume and see that the long title ends inside the sheet. I regenerated the original 0.001 mm all-W cube with `python facet.py proof tiny.json DEST`, independently converted its SVG with Inkscape and extracted the rendered PDF text. It has all 56 title W's (48 in V1), 0.001 × 0.001 × 0.001 mm, 1e-09 mm³ and 100.0% yield. The CLI also reports 1e-09 mm³. The shipped three-page landscape PDF has pages 841.92 × 594.96 pt. Page 1 contains the full diagram, page 2 F001–F011, and page 3 F012–F025 with repeated headings. No row missing in the stored document.

I ran `python -m unittest discover -s tests -v` (16 passed), verified the original V1 proof using V3, and exported and verified the public locked-wedge example (2 cuts, 5 surviving faces, 2.250000 mm³). All 15 analytic configurations from `PYTHONPATH=. python tests/meet_oracle.py` reproduced the frozen JSON byte-for-byte. My earlier all-triples half-space oracle still matched all 828 meetpoint rows over both Meridian design histories, worst volume error 2.45e-10 mm³.

My separate locked design used a 2 × 4 × 6 blank, table at z=0.75, 16-tooth gear and a crown 45° cut at index 4, constrained by rough−X, rough+Y and F001. The picked vertex was (−1,2,0.75). In this orientation the retained region obeys x+z ≤ −0.25. Integration through the rectangular part and triangular shoulder gives 22 mm³; the 45° rectangle has area 8√2 mm². The actual proof returned signed offset −0.17677669529663675 mm, 22.0 mm³ and 11.313708498984758 mm². Adding a second index to that same locked tier rejected step 3 with inactive F001 and published no incomplete destination. This exercised a newly derived rotated cut and its failure pathway. No physical cutting or optical assessment was involved.

| Artifact | Frozen SHA-256 |
|---|---|
| evidence/sheet-preview.png | 769ca5ccb2aa0779dfadb03a2029a220af0ffac23e128cbb5b15f1ab0ff0bc30 |
| evidence/schedule-preview.png | 286c6578ea2576938e65003087f026c5b00678f4c4ebed0b711f9cfad4c26978 |
| evidence/boundary-preview.png | 924d6912067db36aca004bca712172571f3982a74ad4fb8d76d946cec6252ad8 |
| evidence/meridian-sheet.pdf | c133226b310d82b6c78f74b5f32d6b617293275214a25e22598839f6f597e95d |
| evidence/meridian/print.html | bb4b16e9b6a9e3a7c467f6101e36eaefb58bc7feb54efd5ce459c1b1a13cb806 |
| evidence/meridian/sheet.svg | 83bd8def9c277075d418fe3ab92388e4b1d2e8673efdffdfc0f3692d669cd178 |
| evidence/meridian/ledger.json | cc9d4d69849235fe7da176721536f2730e40d28f0ced3d2b8bc2c6aeda33d42d |

## P12

**Pass. Piped transcript wrapping and singular grammar are fixed. The action survey reports decision-relevant alternatives and preserves progress.** From a fresh Silt Stair CLI session I saved a journal, requested a survey, returned to the map and saved again. Both files matched byte-for-byte. The initial survey gave 3, 3 and 4 beats to restore for pulses 1 and 2 and wait, respectively. After pulse 1, both further strikes were correctly reported unreachable and wait led to a two-beat route. I completed it with wait, pulse 2. The terminal survey then said the room had ended, and replay printed “1 room in journal.” On First Light, hint now prints “1 beat to restore.” Its opening survey reports pulse 1 restores in 1 beat, pulse 2 causes a crossing and takes 2 beats, and wait takes 2 beats. These inputs included save, map, survey, pulse, wait, success and quit through the public interface.

With COLUMNS=39 and ordinary piped input/output, the largest line was 39 characters, with zero carriage returns, zero ANSI escapes and zero stray prompts. The same first-round case had produced a concatenated 42-column title. `python -m unittest -v` passed 7 tests, `python tools/audit.py` reproduced the recorded enumeration byte-for-byte and full public campaign replay exactly matched the previous 41-beat trace. My independent graph-distance/history oracle again found shortest lengths 1,3,6,7,8,7,9 with 1,2,1,2,3,2,8 optimal tapes. The original blind Silt play and game image assessment still apply because those maps, rules and images are unchanged. One independent agent playthrough does not estimate human difficulty.

| Artifact | Frozen SHA-256 |
|---|---|
| evidence/choice-survey.txt | 7969629ab6b7351b5fed079333b12858c9092fd60ad6da18e4513942d5635baf |
| evidence/field-forecast.png | 15fc1bd19748c12e4543a8d3fbcba6a63faeea8bc6174fcb75442932dfb45c01 |
| evidence/pocket-echo.png | 8d84ae7d0bc84e8a3468e766de593d1b410ff8b5c7771f615c7a965e1d483801 |
| evidence/canopy-restored.png | 482f0f9687ee05be471af45dfb9792fa3e7a4f63a1ac94478a2a9092508f4643 |
