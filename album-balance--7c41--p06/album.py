#!/usr/bin/env python3
"""Render a verified 24-bit PCM album with a single common gain."""
import argparse
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


PEAK_RESERVE_DB = 0.11


class AlbumError(Exception):
    pass


def command(args, cwd=None):
    proc = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, errors="replace", cwd=cwd)
    if proc.returncode:
        raise AlbumError(f"{args[0]} failed: {proc.stderr.strip()[-900:]}")
    return proc


def probe(path):
    data = json.loads(command(["ffprobe", "-v", "error", "-show_streams",
                               "-show_format", "-of", "json", str(path)]).stdout)
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    if len(audio) != 1 or data["format"]["format_name"] not in {"wav", "flac"}:
        raise AlbumError(f"{path.name}: expected one WAV/FLAC audio stream")
    stream = audio[0]
    rate, channels = int(stream["sample_rate"]), int(stream["channels"])
    if channels not in (1, 2) or rate not in (44100, 48000, 88200, 96000):
        raise AlbumError(f"{path.name}: use mono/stereo, 44.1/48/88.2/96 kHz")
    return rate, channels


def ffmpeg(*args, cwd=None):
    return command(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-xerror",
                    "-filter_threads", "1", *args], cwd)


def decode(source, raw, channels):
    ffmpeg("-v", "error", "-i", str(source), "-map", "0:a:0", "-f", "f64le",
           "-c:a", "pcm_f64le", str(raw))
    frames, remainder = divmod(raw.stat().st_size, 8 * channels)
    if not frames or remainder:
        raise AlbumError(f"{source.name}: no complete decoded stream")
    return frames


def read_raw(paths, rate, channels):
    # Only our numbered filenames reach the concat protocol.
    return ["-f", "f64le", "-ar", str(rate), "-ac", str(channels),
            "-i", "concat:" + "|".join(p.name for p in paths)]


def meter_summary(paths, rate, channels, filters):
    result = ffmpeg(*read_raw(paths, rate, channels), "-af", filters,
                    "-f", "null", "-", cwd=paths[0].parent)
    return result.stderr.rsplit("Summary:", 1)[-1]


def measure(paths, rate, channels):
    summary = meter_summary(paths, rate, channels, "ebur128=framelog=quiet")
    # Flush the final partial block and the peak interpolator into silence.
    # Only this meter receives the padding; programme loudness and audio do not.
    integrated = re.search(r"I:\s+([-\d.]+) LUFS", summary)
    threshold = re.search(r"Threshold:\s+([-\d.]+) LUFS", summary)
    if not (integrated and threshold):
        raise AlbumError("FFmpeg did not return the ebur128 loudness summary")
    i, gate = float(integrated[1]), float(threshold[1])
    return {"lufs": None if i == -70 and gate == 0 else i,
            "dbtp": true_peak(paths, rate, channels)}


def true_peak(paths, rate, channels):
    summary = meter_summary(paths, rate, channels,
                            "apad=pad_dur=0.5,ebur128=peak=true:framelog=quiet")
    peak = re.search(r"Peak:\s+(-?inf|[-\d.]+) dBFS", summary)
    if peak is None:
        raise AlbumError("FFmpeg did not return the ebur128 peak summary")
    value = float(peak[1])
    return value if math.isfinite(value) else None


def peak_evidence(files, tracks, joint, maximum, rate, channels):
    """Attribute a rounded meter maximum to continuous and/or standalone playback."""
    evidence = {
        "continuous_album": joint["dbtp"] == maximum,
        "standalone_track_ids": [i for i, m in enumerate(tracks, 1) if m["dbtp"] == maximum],
        "adjacent_pairs_matching_dbtp": [],
    }
    if evidence["continuous_album"] and not evidence["standalone_track_ids"]:
        for index in range(1, len(files)):
            pair_peak = (maximum if len(files) == 2 else
                         true_peak(files[index-1:index+1], rate, channels))
            if pair_peak == maximum:
                evidence["adjacent_pairs_matching_dbtp"].append([index, index + 1])
    return evidence


def read_group(files, rate, channels):
    tracks = [measure([p], rate, channels) for p in files]
    joint = measure(files, rate, channels) if len(files) > 1 else tracks[0]
    peaks = [m["dbtp"] for m in [joint, *tracks] if m["dbtp"] is not None]
    return tracks, joint, max(peaks, default=None)


def fingerprint(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def render(sources, target, ceiling, destination):
    if not -40 <= target <= -5 or not -12 <= ceiling <= -0.1:
        raise AlbumError("target must be -40..-5 LUFS and ceiling -12..-0.1 dBTP")
    sources = [p.resolve(strict=True) for p in sources]
    configs = [probe(path) for path in sources]
    rate, channels = configs[0]
    if len(set(configs)) != 1:
        raise AlbumError("all tracks must have the same sample rate and channel count")
    dest = destination.absolute()
    if not dest.parent.is_dir():
        raise AlbumError("destination parent must exist")
    lock = dest.parent / ("." + dest.name + ".album-balance.lock")
    with contextlib.ExitStack() as stack:
        with lock.open("x", encoding="ascii") as f:
            f.write(str(os.getpid()))
        stack.callback(lock.unlink)
        if os.path.lexists(dest):
            raise AlbumError("destination already exists")
        temp = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=dest.parent)))
        output = temp / "release"
        output.mkdir()
        inputs, frames, receipts = [], [], []
        for i, source in enumerate(sources, 1):
            raw = temp / f"in{i:04}.f64"
            frames.append(decode(source, raw, channels))
            inputs.append(raw)
            receipts.append({"source": source.name, "frames": frames[-1],
                             "decoded_f64le_sha256": fingerprint(raw)})
        before, joint, peak = read_group(inputs, rate, channels)
        if joint["lufs"] is None or peak is None:
            raise AlbumError("album has no gated integrated measurement (too short or quiet)")
        desired = target - joint["lufs"]
        # Meter reports tenths of a dB. Reserve 0.11 dB for rounding.
        peak_budget = ceiling - peak - PEAK_RESERVE_DB
        gain = min(desired, peak_budget)
        outputs = []
        for i, raw in enumerate(inputs):
            name = f"{i + 1:03}.wav"
            wav = output / name
            ffmpeg("-v", "error", *read_raw([raw], rate, channels), "-af",
                   f"volume={gain:.12f}dB:precision=double", "-c:a", "pcm_s24le",
                   "-rf64", "auto", str(wav), cwd=temp)
            copy = temp / f"out{i:04}.f64"
            if probe(wav) != (rate, channels) or decode(wav, copy, channels) != frames[i]:
                raise AlbumError(f"{name}: output format or sample count changed")
            outputs.append(copy)
            receipts[i].update(file=name, before=before[i], wav_sha256=fingerprint(wav))
        after, final, final_peak = read_group(outputs, rate, channels)
        if final_peak is None or final_peak > ceiling or final["lufs"] is None:
            raise AlbumError(f"verification failed: output {final}, maximum peak {final_peak}")
        constrained = gain + 1e-9 < desired
        if not constrained and abs(target - final["lufs"]) > 0.15:
            raise AlbumError(f"rendered loudness {final['lufs']} outside target tolerance")
        for track, measurement in zip(receipts, after):
            track["after"] = measurement
        report = {"schema": 1, "meter": command(["ffmpeg", "-version"]).stdout.splitlines()[0],
                  "sample_rate_hz": rate, "channels": channels, "target_lufs": target,
                  "ceiling_dbtp": ceiling, "before": joint, "after": final,
                  "worst_input_dbtp": peak, "worst_output_dbtp": final_peak,
                  "shared_gain_db": round(gain, 6), "status": "peak_limited" if constrained else "target_met",
                  "tracks": receipts,
                  "gain_decision": {
                      "target_gain_db": round(desired, 6),
                      "peak_budget_db": round(peak_budget, 6),
                      "rounding_reserve_db": PEAK_RESERVE_DB,
                      "gain_shortfall_db": round(desired - gain, 6),
                      "input_peak_witness": peak_evidence(inputs, before, joint, peak, rate, channels),
                      "output_peak_witness": peak_evidence(outputs, after, final, final_peak, rate, channels),
                  }}
        (output / "report.json").write_text(json.dumps(report, indent=2,
                   ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
        if os.path.lexists(dest):
            raise AlbumError("destination appeared during rendering")
        output.rename(dest)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+", help="WAV/FLAC in playback order")
    parser.add_argument("-o", "--output", type=Path, required=True, help="new release directory")
    parser.add_argument("--target", type=float, default=-18, help="integrated album LUFS")
    parser.add_argument("--ceiling", type=float, default=-1, help="maximum true peak in dBTP")
    args = parser.parse_args()
    try:
        report = render(args.inputs, args.target, args.ceiling, args.output)
    except (AlbumError, OSError) as error:
        parser.exit(2, f"album-balance: {error}\n")
    print(f"{report['status']}  {report['after']['lufs']} LUFS  "
          f"{report['worst_output_dbtp']} dBTP  gain {report['shared_gain_db']} dB  {args.output}")


if __name__ == "__main__":
    main()
