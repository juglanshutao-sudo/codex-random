"""Compose and measure audio editions of ASCII graymap scores."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RATE = 8192
WINDOW = 256
MAX_ROWS = 32
MAX_COLS = 512


def read_plate(path):
    if path.stat().st_size > 160000:
        raise ValueError("plate exceeds 160 kB")
    words = " ".join(line.split("#", 1)[0] for line in path.read_text("ascii").splitlines()).split()
    if len(words) < 4 or words[0] != "P2":
        raise ValueError("expected an ASCII PGM (P2) header")
    width, height, maximum = map(int, words[1:4])
    if not (1 <= width <= MAX_COLS and 1 <= height <= MAX_ROWS and 1 <= maximum <= 65535):
        raise ValueError("expected 1–512 columns, 1–32 rows, maximum 1–65535")
    if len(words) != 4 + width * height:
        raise ValueError("pixel count differs from dimensions")
    pixels = np.array([int(x) for x in words[4:]], dtype=np.float64)
    if not np.all(np.isfinite(pixels) & (pixels >= 0) & (pixels <= maximum)):
        raise ValueError("pixel outside gray range")
    return pixels.reshape(height, width) / maximum


def write_plate(path, plate):
    height, width = plate.shape
    with path.open("w", encoding="ascii") as f:
        f.write(f"P2\n{width} {height}\n255\n")
        np.savetxt(f, np.rint(plate.clip(0, 1)*255).astype(int), fmt="%d")


def bins_for(rows):
    return 8 + 3 * np.arange(rows-1, -1, -1)


def synth(plate, step):
    rows, cols = plate.shape
    if not 128 <= step <= 1600:
        raise ValueError("samples per column must be 128–1600")
    time = np.arange(cols*step)
    # Smooth transitions through half a column, flanked by held ink levels.
    x = (time + 0.5) / step - 0.5
    left = np.floor(x).astype(int)
    mix = np.clip((x-left-0.25)*2, 0, 1)
    mix = (1 - np.cos(np.pi*mix))/2
    sound = np.zeros(len(time))
    for i, (row, k) in enumerate(zip(plate, bins_for(rows))):
        amp = (1-mix)*row[left.clip(0, cols-1)] + mix*row[(left+1).clip(0, cols-1)]
        phase = np.pi*i*(i+1)/rows
        sound += amp * np.sin(2*np.pi*(time % WINDOW)*k/WINDOW + phase)
    # Short edge fades prevent broadband clicks from entering/exiting a piece.
    fade = min(32, len(time)//4)
    ramp = np.sin(np.linspace(0, np.pi/2, fade))**2
    sound[:fade] *= ramp
    sound[-fade:] *= ramp[::-1]
    gain = 0.9/max(1.0, float(np.max(np.abs(sound))))
    pcm = np.rint(sound*gain*32767).astype("<i2")
    return pcm, dict(format="sonogram-1", rows=rows, columns=cols, samples_per_column=step, gain=gain)


def save_audio(path, pcm):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        stream.writeframes(pcm.tobytes())


def recover(audio, layout):
    if not isinstance(layout, dict) or layout.get("format") != "sonogram-1":
        raise ValueError("unrecognized layout")
    fields = ["rows", "columns", "samples_per_column"]
    if any(type(layout.get(k)) is not int for k in fields):
        raise ValueError("invalid layout dimensions")
    rows, cols, step = (layout[k] for k in fields)
    if not (1 <= rows <= MAX_ROWS and 1 <= cols <= MAX_COLS and 128 <= step <= 1600):
        raise ValueError("layout sizes out of bounds")
    gain = layout.get("gain")
    if type(gain) not in (int, float) or not math.isfinite(gain) or not (0.9/rows-1e-10 <= gain <= 0.9):
        raise ValueError("invalid gain")
    with wave.open(str(audio), "rb") as stream:
        if stream.getparams()[:4] != (1, 2, RATE, cols*step):
            raise ValueError("WAV format or length differs from layout")
        raw = stream.readframes(cols*step)
        if len(raw) != cols*step*2:
            raise ValueError("truncated PCM")
    samples = np.frombuffer(raw, dtype="<i2").astype(float)/32767
    padded = np.pad(samples, WINDOW//2)
    window = np.hanning(WINDOW+1)[:-1]
    offsets = step//2 + np.arange(cols)*step
    frames = padded[offsets[:, None] + np.arange(WINDOW)] * window
    magnitudes = np.abs(np.fft.rfft(frames, axis=1)).T
    # Correct coherent gain where a short edge column sees the entrance/exit fade.
    envelope = np.ones(samples.size)
    fade = min(32, samples.size//4)
    ramp = np.sin(np.linspace(0, np.pi/2, fade))**2
    envelope[:fade] *= ramp
    envelope[-fade:] *= ramp[::-1]
    padded_envelope = np.pad(envelope, WINDOW//2)
    normalization = (padded_envelope[offsets[:, None]+np.arange(WINDOW)] * window).sum(axis=1)
    return magnitudes[bins_for(rows)] * (2/normalization/gain)


def measurements(target, measured):
    error = np.abs(measured-target)
    dark = measured[target == 0]
    return dict(normalized_mae=float(error.mean()), worst_error=float(error.max()),
                dark_peak=float(dark.max()) if dark.size else None,
                above_full_scale_fraction=float((measured > 1.005).mean()))


def proof(path, title, target, measured, step):
    bg = "#f2e9d6"
    ink = "#241e1a"
    red = "#ab422c"
    canvas = Image.new("RGB", (1040, 706), bg)
    draw = ImageDraw.Draw(canvas)
    def label(x, y, s, size=20, color=ink):
        draw.text((x, y), s, fill=color, font=ImageFont.load_default(size=size))
    label(44, 22, title[:44], 40)
    label(44, 83, f"{target.shape[1]} columns   /   {target.shape[0]} carriers   /   {target.shape[1]*step/RATE:.2f} seconds", 19)
    error = np.abs(measured-target)
    scale = 1 if error.max() == 0 else min(10000, max(1, int(0.8/error.max())))
    for y, values, caption, pigment in [(134,target,"Score",ink),(319,measured,"From WAV",ink),(504,(error*scale),f"Absolute error (x{scale})",red)]:
        label(44, y, caption, 22, pigment)
        pixels = (values.clip(0,1)*255).astype("uint8")
        plate = Image.fromarray(pixels).resize((950,128), Image.Resampling.NEAREST)
        swatch = Image.new("RGB", plate.size, "#e6dbc4")
        swatch.paste(pigment, (0,0,*plate.size), plate)
        canvas.paste(swatch,(44,y+36))
    label(44,674,"Time increases to the right.    Pitch rises upward.    Dark ink = loud.",16)
    canvas.save(path)


def render(args):
    if args.out.exists():
        raise ValueError("output directory already exists")
    target = read_plate(args.plate)
    pcm, layout = synth(target, args.step)
    dest = Path(tempfile.mkdtemp(dir=args.out.parent, prefix=".letterpress-"))
    try:
        save_audio(dest/"edition.wav", pcm)
        (dest/"layout.json").write_text(json.dumps(layout, indent=2)+"\n")
        measured = recover(dest/"edition.wav", layout)
        write_plate(dest/"recovered.pgm", measured)
        (dest/"metrics.json").write_text(json.dumps(measurements(target, measured), indent=2)+"\n")
        proof(dest/"proof.png", args.title or args.plate.stem, target, measured, args.step)
        os.rename(dest, args.out)
    finally:
        if dest.exists():
            shutil.rmtree(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    make = subs.add_parser("render", help="make a new edition directory")
    make.add_argument("plate", type=Path)
    make.add_argument("out", type=Path)
    make.add_argument("--step", type=int, default=384)
    make.add_argument("--title")
    read = subs.add_parser("read", help="recover a PGM using only audio and layout")
    for name in ("wav", "layout", "output"):
        read.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.action == "render":
        render(args)
    else:
        if args.output.exists():
            raise ValueError("output already exists")
        write_plate(args.output, recover(args.wav, json.loads(args.layout.read_text())))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, OverflowError, wave.Error, EOFError) as err:
        sys.exit(f"letterpress: {err}")
