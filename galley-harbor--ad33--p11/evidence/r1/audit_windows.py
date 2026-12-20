"""Independently trace the released FLACs to the two masters and six source WAVs.

Run: python3 audit_windows.py PATH_TO_PROJECT > windows.json
Requires Python 3, NumPy, ffprobe and ffmpeg. No source project modules are imported.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def wav(path):
    with wave.open(str(path), "rb") as src:
        check((src.getnchannels(), src.getsampwidth(), src.getframerate()) == (1, 2, 48000), str(path))
        return np.frombuffer(src.readframes(src.getnframes()), "<i2")


def flac(path):
    stream, = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels,bits_per_raw_sample",
        "-of", "json", str(path),
    ]))["streams"]
    check(stream == dict(codec_name="flac", sample_rate="48000", channels=1, bits_per_raw_sample="16"), str(path))
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "s16le", "pipe:1",
    ])
    return np.frombuffer(raw, "<i2")


def run(root):
    score = json.loads((root / "scores/performance.json").read_bytes())
    levels = json.loads((root / "audio/windows/levels.json").read_bytes())
    anchors = json.loads((root / "audio/anchors.json").read_bytes())
    scenes = {"one": "harbor", "two": "galley"}
    mixes = {part: wav(root / "audio" / (scene + ".wav")) for part, scene in scenes.items()}
    sources = {}
    common = flac(root / "audio/stems/shared.flac")
    total = score["seconds"] * 48000
    check(len(common) == total and len(levels) == len(anchors) == len(score["anchors"]) == 6, "score structure")
    for part, scene in scenes.items():
        file = root / "audio" / (scene + ".wav")
        context = flac(root / "audio/stems" / (scene + "-context.flac"))
        check(len(mixes[part]) == len(context) == total, scene + " duration")
        error = int(np.abs(mixes[part].astype("int32") - context - common).max())
        check(error == 0, scene + " master minus context differs from common stem")
        sources[scene] = {"file": "audio/" + file.name, "wav_sha256": digest(file.read_bytes()),
                          "pcm_sha256": digest(mixes[part].tobytes()), "frames": total,
                          "scene_minus_context_minus_shared_max_abs_lsb": error}
    known = np.zeros(total, dtype="<i2")
    rows = []
    for cue, (timing, anchor, window) in enumerate(zip(score["anchors"], anchors, levels), start=1):
        uid = timing["id"]
        dry_file = root / "audio/source" / (uid + ".wav")
        original = wav(dry_file)
        at = round(timing["at"] * 48000)
        start = max(0, at - 4 * 48000)
        end = min(total, at + len(original) + 4 * 48000)
        check(anchor["id"] == uid and anchor["start_frame"] == at and anchor["sample_count"] == len(original), uid)
        check(window["number"] == cue and window["start_frame"] == start and window["frames"] == end - start
              and window["anchor_offset"] == at - start, uid + " manifest boundary")
        check(digest(original.tobytes()) == anchor["pcm_sha256"], uid + " dry hash")
        known[at:at + len(original)] = original
        dry = np.zeros(end - start, dtype="<i2")
        dry[at-start:at-start + len(original)] = original
        row = dict(cue=cue, source_id=uid, source_pcm_sha256=digest(original.tobytes()),
                   anchor_start_frame=at, source_frames=len(original), anchor_ends_exclusive=at + len(original),
                   window_start_frame=start, window_end_exclusive=end, anchor_offset_frames=at - start, tracks={})
        for part in ("one", "two", "dry"):
            file = root / f"audio/windows/{cue:02}/{part}.flac"
            actual = flac(file)
            source = dry if part == "dry" else mixes[part][start:end]
            gain = window["parts"][part]["gain"]
            expected = np.rint(source.astype("float64") * gain).astype("int32")
            check(len(actual) == len(expected), str(file) + " duration")
            error = int(np.abs(expected - actual).max())
            check(error == 0, f"{file}: residual {error}")
            row["tracks"][part] = dict(asset=file.relative_to(root).as_posix(), sha256=digest(file.read_bytes()),
                                       pcm_sha256=digest(actual.tobytes()), master=scenes.get(part, "shared source"),
                                       gain=gain, frames=len(actual), max_abs_error_lsb=error)
        rows.append(row)
    check(np.array_equal(common, known), "whole shared stem disagrees with six separately decoded source WAVs")
    return dict(kind="TECH_ONLY_PCM_PROVENANCE", method="lossless FLAC decode against rounded gain times score-derived PCM slices",
                rate_hz=48000, bits=16, channels=1, sources=sources, windows=rows,
                shared_pcm_sha256=digest(common.tobytes()), total_window_clips=18,
                ffmpeg=subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0],
                numpy=np.__version__, python=sys.version.split()[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    result = run(parser.parse_args().project.resolve())
    print(json.dumps(result, indent=2, ensure_ascii=False))
