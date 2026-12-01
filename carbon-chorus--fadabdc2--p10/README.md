# Carbon Chorus · 炭笔合唱

[Play the 22-second film](evidence/edition/carbon-chorus.mp4) · [View the five-frame contact sheet](evidence/edition/contact.jpg) · [Read the time score](docs/score.md)

An oxide pencil makes a bend on a sheet of paper. Forty graphite voices pull the bend into a pleat and turn it into a knot. Someone rubs the page. In the rubbed space, a single black pencil remembers the bend. The dry sound of the pencils opens into a low chord as the voices crowd together.

Edition **619** is an original 768 × 432, 24 fps H.264/AAC film. The first and final gestures are small. Watch at native size with sound. The MP4 plays directly in a standard video player.

## Render an edition

Use Python 3.12, Pillow, NumPy, and an FFmpeg build with ffprobe, libx264 and the native AAC encoder on PATH. This release used Python 3.12.14, Pillow 13.0.0, NumPy 2.3.5 and FFmpeg/ffprobe 7.1.5. No service credentials or model downloads are involved.

```sh
python -m pip install -r requirements.txt
python -B render.py --seed 619 --width 768 --fps 24 --out edition
python -B verify.py
```

The render prints `Edition 619 | 768x432 | 528 frames | edition/carbon-chorus.mp4`. Open that file. The same directory contains five PNGs extracted from the encoded film, a contact sheet, and an edition record with the score times and hashes. Reusing an output directory replaces the artifacts with the new edition.

For a small second edition, run `python -B render.py --seed 620 --width 320 --fps 12 --out edition-620`. The integer seed changes pencil entry, pressure, relative position, orbital shape, paper and sound excitation. The scored gestures and 22-second duration survive the change. Widths of 160–1920 in multiples of 32 preserve an even 16:9 picture. Supported output rates are 8, 12 and 24 fps. Low-resolution output coarsens the pencil tooth.

## How it was made

- [carbon.py](carbon.py) integrates a leader and delayed voices at 96 ticks per second. The position, pressure and side streak of each nib accumulate on a fixed fibrous sheet. When a ragged sweep lifts pigment, a small bound fraction stays in the paper.
- [sound.py](sound.py) turns speeds and entry times from the same score into dry contact impulses, filtered friction and pitched resonances. It synthesizes a separate rub for the eraser and makes room for a quiet interval before the reply.
- [render.py](render.py) pipes RGB frames to FFmpeg, muxes the generated mono track, then extracts the representative frames from the resulting movie. Each custom edition remains playable without the renderer.
- [verify.py](verify.py) decodes the entire release, reproduces it from the public command, compares same-seed picture and sound, and compares the dark drawing in a second edition. Exact hashes describe the recorded rendering environment. The run checks pictures and signal levels. It does not establish how a new audience will interpret a gesture. [Verification results](evidence/verification.json)

## Materials and provenance

All moving marks, substrate, colours, gestures, grain, and sounds are synthesized by this source. The film uses no scanned sheets, stock recordings, footage, sampled scores or embedded fonts. The contact-sheet captions use Pillow’s default rasterized text. This project’s original code and assets are provided under the [MIT license](LICENSE). FFmpeg, NumPy and Pillow remain separate dependencies under their respective licenses. Three primary accounts informed decisions about timing, marks and residue. No media from those works was reproduced. [Reference observations and initial artistic charter](docs/charter.md)

The owner used a design preflight, primary-source web search, a V0 contact-sheet probe, Python/Pillow/NumPy and FFmpeg/ffprobe for rendering and validation. [Development record](docs/stages.md)
