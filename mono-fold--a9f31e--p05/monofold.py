"""Locate sustained energy losses in an equal-weight stereo-to-mono fold."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np


class AudioError(ValueError):
    """User-facing format, parameter or consistency error."""


@contextmanager
def stereo_reader(path):
    with path.open("rb") as raw, wave.open(raw, "rb") as stream:
        initial = stamp(raw)
        if stream.getnchannels() != 2 or stream.getsampwidth() not in (1, 2, 3, 4):
            raise AudioError("expected a two-channel 8/16/24/32-bit integer PCM WAV")
        if stream.getnframes() < 1 or stream.getframerate() < 1:
            raise AudioError("empty WAV or invalid sample rate")
        yield stream, raw, initial


def samples(stream, count):
    width = stream.getsampwidth()
    raw = stream.readframes(count)
    if len(raw) != count * 2 * width:
        raise AudioError("short PCM data: the WAV ends before its declared frame count")
    if width == 1:
        data = np.frombuffer(raw, dtype=np.uint8).astype(np.float64) - 128
    elif width == 3:
        triples = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        packed = triples[:, 0] | (triples[:, 1] << 8) | (triples[:, 2] << 16)
        data = (packed ^ 0x800000) - 0x800000
    else:
        data = np.frombuffer(raw, dtype=f"<i{width}")
    return data.reshape(-1, 2).astype(np.float64) / (1 << (8 * width - 1))


def stamp(reader):
    stat = os.fstat(reader.fileno())
    return stat.st_size, stat.st_mtime_ns


def verify_source(reader, initial):
    if stamp(reader) != initial:
        raise AudioError("the opened source changed during processing; retry on a stable recording")


def sha256(reader):
    # Use the same open file as wave; restore its cursor before decoding resumes.
    position = reader.tell()
    try:
        reader.seek(0)
        digest = hashlib.sha256()
        for block in iter(lambda: reader.read(1 << 20), b""):
            digest.update(block)
        return digest.hexdigest()
    finally:
        reader.seek(position)


@contextmanager
def output(path, inputs, force=False):
    for source in inputs:
        if path.resolve() == source.resolve() or (path.exists() and os.path.samefile(path, source)):
            raise AudioError("the output must differ from each input")
    if path.exists() and not force:
        raise AudioError(f"output exists: {path} (use --force to replace it)")
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".monofold-")
    os.close(fd)
    try:
        yield temporary
        if force:
            os.replace(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def level(power):
    return None if power == 0 else round(10 * math.log10(power), 6)


def metrics(block):
    # AC energy excludes DC biases; decoding and monitoring still use original samples.
    left, right = (block - np.mean(block, axis=0)).T
    le, re = np.mean(left * left), np.mean(right * right)
    mid = np.mean(((left + right) / 2) ** 2)
    side = np.mean(((left - right) / 2) ** 2)
    corr = None if le == 0 or re == 0 else float(np.mean(left * right) / math.sqrt(le * re))
    return mid, side, None if corr is None else max(-1., min(1., corr))


def scan(path, window_ms, hold_ms, loss_db, gate_dbfs, band=None):
    with stereo_reader(path) as (stream, raw, initial):
        rate, count = stream.getframerate(), stream.getnframes()
        span = max(1, round(window_ms * rate / 1000))
        hold = max(1, math.ceil(hold_ms * rate / 1000))
        if band is not None:
            lo, hi = band
            if not 0 <= lo < hi <= rate / 2:
                raise AudioError("band edges must increase within [0, Nyquist]")
            bins = np.fft.rfftfreq(min(span, count), d=1 / rate)
            if not np.any((bins > 0) & (bins >= lo) & (bins <= hi)):
                raise AudioError("band contains no AC frequency bin; increase the analysis window")
        gate, retention = 10 ** (gate_dbfs / 10), 10 ** (-loss_db / 10)
        events, active_frames, run = [], 0, None

        def finish():
            if run is not None and run["end_frame"] - run["start_frame"] >= hold:
                events.append(run)

        for start in range(0, count, span):
            stop = min(start + span, count)
            block = samples(stream, stop - start)
            if band is not None:
                # Orthogonal real DFT projection, with identical bins on both channels.
                bins = np.fft.rfftfreq(len(block), d=1 / rate)
                spectrum = np.fft.rfft(block, axis=0)
                spectrum[(bins < lo) | (bins > hi)] = 0
                block = np.fft.irfft(spectrum, n=len(block), axis=0)
            mid, side, corr = metrics(block)
            reference = mid + side
            active = reference > 0 and reference >= gate
            if active:
                active_frames += stop - start
            ratio = mid / reference if active else 1.
            if not active or ratio > retention:
                finish()
                run = None
                continue
            if run is None:
                run = {"start_frame": start}
                worst = 2.
            run["end_frame"] = stop
            if ratio < worst:
                worst = ratio
                run["worst_window"] = {
                    "start_frame": start, "end_frame": stop,
                    "loss_db": None if ratio == 0 else -level(ratio),
                    "complete_null": bool(ratio == 0), "mid_dbfs": level(mid),
                    "side_dbfs": level(side), "correlation": corr,
                }
        finish()
        fingerprint = sha256(raw)
        verify_source(raw, initial)
        return {
            "format": "monofold/1", "file": path.name, "sha256": fingerprint,
            "sample_rate": rate, "frames": count, "active_frames": active_frames,
            "settings": {"window_frames": span, "minimum_event_frames": hold,
                         "loss_db": loss_db, "gate_dbfs": gate_dbfs,
                         **({"band_hz": list(band)} if band is not None else {})},
            "events": [dict(id=i, start_s=e["start_frame"]/rate,
                            end_s=e["end_frame"]/rate, **e) for i,e in enumerate(events, 1)]
        }


def report_range(path, source, number, rate, count):
    report = json.loads(path.read_text())
    if not isinstance(report, dict) or report.get("format") != "monofold/1":
        raise AudioError("expected a monofold/1 JSON report")
    if report.get("sha256") != sha256(source) or (report.get("sample_rate"), report.get("frames")) != (rate, count):
        raise AudioError("report does not match this WAV; scan the intended file")
    events = report.get("events")
    if not isinstance(events, list) or not 1 <= number <= len(events):
        raise AudioError(f"no event {number} in report")
    event = events[number - 1]
    if not isinstance(event, dict) or event.get("id") != number:
        raise AudioError("invalid event record")
    start, end = event.get("start_frame"), event.get("end_frame")
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= count:
        raise AudioError("invalid event frame range")
    return start, end


def listen(args):
    with stereo_reader(args.input) as (stream, raw, initial):
        rate, count = stream.getframerate(), stream.getnframes()
        inputs = [args.input]
        if args.report is not None:
            if args.event is None or args.start is not None or args.end is not None:
                raise AudioError("use --report with --event, or use --start with --end")
            start, end = report_range(args.report, raw, args.event, rate, count)
            inputs.append(args.report)
        else:
            if args.event is not None or args.start is None or args.end is None:
                raise AudioError("give --start and --end in seconds, or --report and --event")
            if not 0 <= args.start < args.end <= count / rate:
                raise AudioError("time range must lie inside the recording")
            start, end = round(args.start * rate), round(args.end * rate)
            if start >= end:
                raise AudioError("range rounds to zero frames")
        pad = round(args.pad * rate)
        start, end = max(0, start - pad), min(count, end + pad)
        stream.setpos(start)
        with output(args.output, inputs, args.force) as tmp, wave.open(tmp, "wb") as mono:
            mono.setparams((1, 2, rate, end - start, "NONE", "not compressed"))
            for pos in range(start, end, 65536):
                block = samples(stream, min(65536, end - pos))
                folded = np.mean(block, axis=1)
                pcm = np.rint(folded * 32768).clip(-32768, 32767).astype("<i2")
                mono.writeframesraw(pcm.tobytes())
            verify_source(raw, initial)
        print(f"{args.output}: mono PCM16, frames [{start}, {end}), {rate} Hz")


def finite(value):
    x = float(value)
    if not math.isfinite(x):
        raise argparse.ArgumentTypeError("expected a finite number")
    return x


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("scan", help="measure mono retention and locate sustained losses")
    audition = commands.add_parser("listen", help="export a mono excerpt, preserving playback level")
    for sub in (analyze, audition):
        sub.add_argument("input", type=Path, metavar="STEREO.wav")
        sub.add_argument("-o", "--output", type=Path, required=True)
        sub.add_argument("--force", action="store_true", help="replace an existing output")
    analyze.add_argument("--window-ms", type=finite, default=100, help="analysis window in ms (default 100)")
    analyze.add_argument("--band-hz", type=finite, nargs=2, metavar=("LOW", "HIGH"),
                         help="analyze only AC frequency bins between these limits, inclusive")
    analyze.add_argument("--hold-ms", type=finite, default=200, help="minimum contiguous event in ms (default 200)")
    analyze.add_argument("--loss-db", type=finite, default=6, help="minimum mono fold loss in dB (default 6)")
    analyze.add_argument("--gate-dbfs", type=finite, default=-60, help="ignore quieter stereo windows (default -60)")
    audition.add_argument("--report", type=Path)
    audition.add_argument("--event", type=int, help="one-based event number")
    audition.add_argument("--start", type=finite, help="start in seconds, inclusive")
    audition.add_argument("--end", type=finite, help="end in seconds, exclusive")
    audition.add_argument("--pad", type=finite, default=0, help="context at both ends, in seconds")
    args = parser.parse_args(argv)
    try:
        if args.command == "scan":
            if not (0 < args.window_ms <= 10000 and args.hold_ms >= 0 and 0 < args.loss_db <= 300
                    and -300 <= args.gate_dbfs <= 0):
                raise AudioError("window must be in (0,10000] ms, hold >= 0, loss in (0,300] dB, gate in [-300,0] dBFS")
            report = scan(args.input, args.window_ms, args.hold_ms, args.loss_db, args.gate_dbfs, args.band_hz)
            with output(args.output, [args.input], args.force) as tmp:
                Path(tmp).write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
            print(f"{len(report['events'])} event(s), {report['frames']} frames -> {args.output}")
            for e in report["events"]:
                loss = e["worst_window"]["loss_db"]
                label = "complete null" if loss is None else f"{loss:.2f} dB loss"
                print(f"  {e['id']:3}  {e['start_s']:.3f}–{e['end_s']:.3f} s  {label}")
        else:
            if args.pad < 0:
                raise AudioError("pad must be nonnegative")
            listen(args)
    except (OSError, ValueError, OverflowError, wave.Error, EOFError) as exc:
        parser.exit(2, f"monofold: {exc or 'unreadable or incomplete WAV'}\n")


if __name__ == "__main__":
    main()
