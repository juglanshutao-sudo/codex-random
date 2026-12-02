# Four Corners

A new, wordless four-shape fuging tune for treble, alto, tenor and bass. All four begin together. In bar 5 the tenor breaks away with a dotted, rising call. The bass and treble answer an octave below and above it. The alto answers on the fifth. After the voices interlace, the closing line returns to the opening gesture and settles on a sustained G-major chord.

[Print the two-page score](demo/four-corners.pdf) · [Play the square](demo/square.mp3) · [Download four-track MIDI](demo/four-corners.mid)

| Practice part | Sounding range in the supplied edition | Fuging entry | MP3 |
| --- | --- | --- | --- |
| Treble | F♯4–D5 | Bar 7 | [Treble](demo/treble.mp3) |
| Alto | B3–A4 | Bar 8 | [Alto](demo/alto.mp3) |
| Tenor | G3–E4 | Bar 5 | [Tenor](demo/tenor.mp3) |
| Bass | G2–D3 | Bar 6 | [Bass](demo/bass.mp3) |

### Sing it

Print both pages at actual size on US Letter, or fit them to A4. Place them side by side for the alto's answer across the page turn. The G-major edition runs 40 seconds at 96 quarter notes per minute. Choose a comfortable octave for your voice. The little 8 under the tenor clef already accounts for the octave between its written and sounding notes.

1. Play your part. The guide sounds your first pitch and taps three more beats. Sing the first note on the next downbeat.
2. Read or sing the syllables below each note. The major scale is **fa sol la fa sol la mi fa**. Triangle means *fa*, oval *sol*, rectangle *la*, and diamond *mi*. An open head with a stem lasts two beats. An open head without a stem lasts four.
3. Count your rests in the second system. Four light taps lead back to your fuging entry. Sing its dotted quarter, eighth, quarter, quarter as a single gesture, then let the line descend.
4. Try your line against the full square. The ensemble track starts straight at bar 1. These additive electronic tones carry pitch and rhythm. The singers supply the syllables.

### Rehearse the entrances

[Play the alto exchange](demo/alto-exchange.mp3). Follow bars 5–9 at 84 beats per minute. Each pass begins with your D and three taps. In the first pass, count three bars while the other voices enter. Four taps in bar 7 lead into the alto answer at **0:11.43**. Sing with that answer. The count-in returns at **0:17.14**. Count the three bars again and supply the missing alto at **0:28.57**, singing “sol la mi sol · fa mi sol” through bar 9.

To make the exchange for your seat, choose a voice, tonic, bar range and tempo. This command alternates the guided excerpt and the same excerpt with the bass removed. It repeats that pair three times and writes one ordinary stereo WAV.

```sh
python four_corners.py rehearse bass-exchange.wav --part bass --from-bar 5 --to-bar 9 --tonic F3 --bpm 84 --cycles 3
```

Each pass opens with the singer's first sounding pitch. The three remaining voices keep the same level between passes. Only the guided pass adds the selected voice and four taps in the bar before its fuging entry. Use `--passes guided` to repeat that pass alone or `--passes open` to practice without the guide. The default exchange spans bars 5–9, including the alto's descending answer on the second page.

### Make a rehearsal copy

Python 3.10+ with NumPy and ReportLab. All source paths resolve relative to the script. Use any writable output directory.

```sh
python -m pip install -r requirements.txt
python four_corners.py --help
python four_corners.py score practice.pdf --tonic F3 --bpm 84
python four_corners.py audio bass-entry.wav --part bass --tonic F3 --bpm 84 --from-bar 5 --to-bar 8
python four_corners.py audio ensemble.wav --tonic F3 --bpm 84
python four_corners.py midi practice.mid --tonic F3 --bpm 84
```

Use the same tonic and tempo for matching exports. The tonic names the tenor's first sounding pitch. Nine spellings cover the eight chromatic pitches from D3 through A3 inclusive. MIDI exports carry the sounding parts, tempo, 4/4 meter and key signature. Audio exports produce 22,050 Hz stereo PCM WAV. Named audio parts include a one-bar preparation and entrance taps by default. Use `--no-cues` for aligned stems, or `--cues` to add preparation to the square. Excerpt endpoints are inclusive. A part with only rests in the selected bars is silent in an uncued WAV. The cued version gives the tonic when the excerpt contains no sounding notes.

### Score and evidence

[The authored scale-degree score](tune.txt) gives every pitch and duration. Integer 1 is the reference tonic. Adding 7 raises a note an octave. One row is one 4/4 bar ordered treble, alto, tenor, bass. The durations `e q dq h w` are eighth, quarter, dotted quarter, half and whole. `Rw` is a whole-bar rest. The PDF, MIDI and practice audio all use this score.

```sh
python -m pip install PyMuPDF
python verify.py
python evidence/probe.py
python evidence/audition.py /tmp/four-corners-audition.wav
python evidence/exchange.py
python demo/build.py
```

The last three commands require FFmpeg with MP3 decoding/encoding. The audition command decodes the ensemble MP3 and all four full-length part MP3s and saves brief windows around the entrances for a listening comparison. The exchange check measures the two passes in the sixth MP3. The demo builder recreates the shipped PDF, MIDI and all six MP3s. [Verification](evidence/verification.txt) · [Decoded audio measurements](evidence/audio.json) · [Iterations, constraints and visual evidence](WORKLOG.md) · [References](DESIGN.md)

This is an original contemporary piece drawing on four-shape singing. A synthesized stereo guide cannot recreate the sound or social experience of singers facing each other in a hollow square. A singer or ensemble has yet to assess the writing in rehearsal.

### Rights

The composition, score data, code, generated edition and guide audio are available under the [MIT License](LICENSE). The four Noto Music glyph outlines used for clefs and key signatures retain the [SIL Open Font License](assets/NOTO-LICENSE). The noteheads and other engraving geometry are drawn by the edition's renderer.

To regenerate the four bundled outlines, install fontTools 4.61.1 and use NotoMusic-Regular.ttf from Debian fonts-noto-core 20201225-2 (SHA-256 `fdf04893f04fabd36261bc5fb4fb2b0ae4da268286318ab8919f34b3e3458397`). From this project directory run `python assets/extract.py /usr/share/fonts/truetype/noto/NotoMusic-Regular.ttf`. The checked-in outlines are sufficient for rendering the score.
