# Sonogram Letterpress · 声谱印版

Draw a score in grayscale. Every horizontal stroke sustains one pitch, a rising line forms a glissando of discrete tones, and a white pixel in the PGM strikes at full amplitude. Render it to a playable WAV and print the image reconstructed from the saved sound.

**Under Current** bends three parallel bands around two rests. **Stair Chimes** breaks ascending chords over a low pedal. Each original miniature lasts 4.50 seconds. Download the WAVs to listen, and use their editable PGM scores to start a new edition.

| Piece | Sound | Printable proof | Editable score |
| --- | --- | --- | --- |
| Under Current | [WAV](examples/under-current/edition.wav) | [PNG](examples/under-current/proof.png) | [PGM](examples/under-current.pgm) |
| Stair Chimes | [WAV](examples/stair-chimes/edition.wav) | [PNG](examples/stair-chimes/proof.png) | [PGM](examples/stair-chimes.pgm) |

![Source and recovered contours for Under Current](examples/under-current/proof.png)

## Create an edition

Use Python 3.11+ with NumPy and Pillow. The versions in requirements.txt reproduce our verification environment. Run in this directory on Linux, macOS, or a comparable Python environment.

```sh
python3 -m pip install -r requirements.txt
python3 press.py render examples/stair-chimes.pgm my-edition --title "Stair Chimes"
python3 press.py read my-edition/edition.wav my-edition/layout.json decoded.pgm
./verify.sh
```

Choose a new output directory and a new decode filename. Open edition.wav in any PCM WAV player. The PNG includes the written score, measurements from reopening the PCM, and an amplified signed-difference layer labeled with its multiplier and peak. Dark ink means a stronger signal. Rust marks excess signal and blue marks loss. The report lists the largest saved-pixel difference, its sign, frequency and time.

The recovered P2 has maximum 65535. metrics.json distinguishes calibrated magnitudes before display clipping and quantization (measured_magnitude) from the actual saved-file values (saved_pgm). The print uses the saved values. Both sets use normalized intensity units, with 1 = full scale. The first largest difference in row-major order is reported for ties. Titles of up to 240 characters flow across additional lines. Use Latin text with Pillow’s bundled proof typeface.

## Write a score

Use plain PGM P2 with 1–512 columns and 1–32 rows, an integer maximum from 1 to 65535, then row-major integer intensities. A value of 0 gives silence. The lowest row represents 256 Hz. Each row upwards adds 96 Hz. For example, this plays a rising then descending two-note figure.

```text
P2
5 2
9
0 0 9 0 0
0 9 0 9 0
```

The sample rate is 8192 Hz. Set `--step 128` for 15.625 ms per column or `--step 1600` for 195.3 ms. Default is 384 samples. A continuous oscillator carries each row. Its height follows a raised-cosine transition between adjacent columns. Fixed row phases reduce crest factor and one global gain prevents clipping. The layout stores timing, gain and geometry. It contains no source pixels.

Independent reading applies a 256-point periodic Hann window to each column center. The tool measures the calibrated magnitude at the known carrier bins. Columns shorter than the window exhibit measurable temporal smear. This is a matched-grid decoder for mono 16-bit PCM with original timing and gain. Resampling, lossy compression, shifts or other signal changes can alter the image. The decoder validates lengths, format and gain.

## Evidence and provenance

[Verification transcript](evidence/verification.txt) · [SciPy comparison](evidence/scipy-reference.txt) · [Stages and environment](STAGES.md) · [Original project brief and sources](DESIGN.md)

SoX spectrogram, librosa STFT and SciPy ShortTimeFFT provided reference behavior for analysis, window alignment and time-frequency measurement. Our writer uses a known discrete carrier grid, limited score dimensions, and a single print convention. The code, example scores and renders were created for this project; numerical transforms use NumPy (BSD), graphics use Pillow (HPND). No external audio recordings or typefaces were imported.
