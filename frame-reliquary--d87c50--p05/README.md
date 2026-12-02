# Frame Reliquary

Extract the full image displayed at every APNG frame and preserve its authored timing. Open any exported still in an image editor or use the exact fractions in the JSON manifest to reassemble a timeline. Input is an APNG file, including files named `.png`. Output is one directory for one playback cycle.

![Lantern Shoal, an original seven-frame lighthouse animation](samples/lantern-shoal.apng)

## Run

Use Python 3.10+ with Pillow. From this folder, install the dependency into your environment and export the included artwork to a new directory.

```sh
python3 -m pip install -r requirements.txt
python3 reliquary.py samples/lantern-shoal.apng my-stills
python3 -m json.tool my-stills/manifest.json
```

The result contains seven PNGs on a 240 × 136 canvas. The fourth appears 11/12 seconds into the cycle. Open [that frame](evidence/lantern-shoal/frame-00004.png) or inspect the [saved export manifest](evidence/lantern-shoal/manifest.json). One cycle takes 97/60 seconds. The source requests infinite playback and includes a separate fallback poster. The poster is excluded from both the sequence and the timeline.

Create a fresh output directory name for each export. Its parent must exist. Invalid input or an occupied destination gives exit code 2 with a diagnostic. Outputs are staged together before publication. The operations witness uses partial transparent tiles, all three disposal modes, both blend modes, split data chunks, a zero delay denominator and a zero-duration frame.

## Read the manifest

Indices are zero-based. Numbered filenames start at one. `rect_xywh` uses pixel coordinates from top left. `fctl_offset` is the byte offset of the chunk's length field in the original APNG and `sequence` is its embedded sequence number. `delay_raw` retains the two unsigned 16-bit fields, including a zero denominator. `delay_s`, `start_s` and `cycle_s` are exact integer or rational strings in seconds. A zero numerator represents an immediate transition. `plays` is the APNG play count, with zero for indefinite. Each `sha256` covers the complete exported PNG file. The source hash identifies the original file.

## Pixel handling and limits

The parser checks chunk CRCs, control and data sequence numbers, canvas bounds, frame counts and compressed scanline size. A static decoder expands each isolated rectangle, including palette transparency and Adam7 interlacing. SOURCE copies straight-alpha samples. OVER combines them in encoded channel space. The displayed canvas is written before applying NONE, clearing the rectangle to transparent black, or restoring its pre-draw contents. First-frame PREVIOUS clears its affected area. Color and physical resolution chunks are copied when present. Grayscale sources are written as grayscale/alpha PNGs; the other outputs use RGBA. Viewer color management may affect the displayed appearance.

The extractor accepts 1/2/4/8-bit PNG color combinations. It reports 16-bit inputs explicitly to prevent precision loss. Limits per job are 128 MiB of input, 32 million canvas pixels, 10,000 frames and one billion full-canvas output pixels. The decompressed ICC profile limit is 1 MiB. Targets are checked before and after staging.

## Audit an archive

Keep the original input under the name recorded in the manifest and install FFmpeg on the command path. Run the read-only auditor after copying a sequence to an archive or restoring it on another machine.

```sh
python3 verify_archive.py samples/lantern-shoal.apng my-stills
```

The audit checks the input digest, the exact directory inventory, every PNG digest, color metadata and canvas size. It reads the original fcTL controls to validate each declared operation and rational timestamp. It then compares every stored RGBA sample with a separate FFmpeg decode of the original APNG. An edited PNG and an updated digest still fail the pixel comparison. A discrepancy reports the first frame, pixel and channel; the comparison is strict, so differing decoder rounding is also reported. The FFmpeg process reads a snapshot of the same bytes that were hashed and emits one playback cycle. The shipped artwork yields 7 frames and 228,480 matching pixels.

## Reproduce

```sh
python3 make_samples.py
python3 -m unittest -v
```

Install FFmpeg for the independent decoder comparison. The three bundled APNGs are original inputs and can be regenerated offline; the `operations` pair has a manually calculated RGBA oracle. [Workflow, targets and inspected references](DESIGN.md) · [Development evidence](ROUNDS.md)

Batch `20261201-d87c50`, P05 · project owner `/root/p05`.

## Source and license provenance

The project authors wrote the extractor, archive auditor and fixture generator. `make_samples.py` draws the lighthouse artwork and assembles the two operations fixtures from pixel values and frame controls. The seven archived stills derive from that artwork. The separately installed Pillow 13.0.0 distribution declares MIT-CMU. The optional Debian FFmpeg 7.1.5 auditor dependency reports GPL-2.0-or-later via `ffmpeg -L`. This project and the repository root contain no separate license grant for the project-authored code or artwork. [Pillow license](https://pillow.readthedocs.io/en/stable/about.html#license) · [FFmpeg licensing and build options](https://ffmpeg.org/legal.html)
