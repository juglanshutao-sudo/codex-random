#!/usr/bin/env python3
"""Render an authored path through the evolving spectrum of a PCM waveform."""
import argparse
from bisect import bisect_right
from contextlib import ExitStack
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np


class InputError(ValueError):
    pass


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_pcm(path):
    with wave.open(str(path), "rb") as reader:
        rate, channels = reader.getframerate(), reader.getnchannels()
        width, count = reader.getsampwidth(), reader.getnframes()
        if reader.getcomptype() != "NONE" or width not in (1, 2, 3, 4):
            raise InputError("source must be integer PCM WAV (8, 16, 24 or 32 bits)")
        if not (1 <= channels <= 32 and 1 <= rate <= 384000 and count):
            raise InputError("source requires 1–32 channels, 1–384000 Hz and at least one sample")
        if count > 80_000_000:
            raise InputError("source exceeds the 80 million sample-frame memory limit")
        signal = np.empty(count, dtype=np.float32)
        for start in range(0, count, 65536):
            n = min(65536, count-start)
            raw = reader.readframes(n)
            if len(raw) != n * channels * width:
                raise InputError("truncated WAV data")
            if width == 3:
                b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
                words = b[:, 0] | b[:, 1] << 8 | b[:, 2] << 16
                values = ((words ^ 0x800000) - 0x800000) / 8388608.0
            elif width == 1:
                values = (np.frombuffer(raw, np.uint8).astype(np.int16) - 128) / 128.0
            else:
                values = np.frombuffer(raw, dtype=f"<i{width}") / float(1 << (8*width-1))
            signal[start:start+n] = values.reshape(n, channels).mean(axis=1)
    info = dict(sample_rate=rate, source_channels=channels, source_bits=width*8,
                source_frames=count, source_duration_s=count/rate)
    return signal, info


def decimal_value(value, field, maximum=86400):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise InputError(f"{field} needs a finite number in seconds")
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise InputError(f"{field} needs a finite number in seconds") from exc
    if not number.is_finite() or number < 0 or number > maximum:
        raise InputError(f"{field} must be between 0 and {maximum}")
    if not number:
        return Fraction(0)
    if number.as_tuple().exponent < -4096:
        raise InputError(f"{field} exceeds 4096 decimal places")
    return Fraction(number)


def score_json(raw):
    # Keep ordinary JSON numbers in their original type for score revisions. For
    # decimals that would lose source digits through float, retain the exact token.
    def exact_literal(token):
        binary = float(token)
        return binary if Decimal(str(binary)) == Decimal(token) else token
    return json.loads(raw, parse_float=exact_literal)


def keys(obj, expected, where):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise InputError(f"{where} requires exactly these fields: {', '.join(expected)}")


@dataclass(frozen=True)
class Phrase:
    gestures: list
    ends: list
    total: int
    attacks: list
    placements: list

    def position(self, sample):
        i = min(bisect_right(self.ends, sample), len(self.gestures)-1)
        row = self.gestures[i]
        frac = min(1.0, max(0.0, (sample-row["out_start"])/(row["out_end"]-row["out_start"])))
        return row["source_from_frame"] + frac*(row["source_to_frame"]-row["source_from_frame"])


def compile_score(score, rate, count):
    fields = ["format", "title", "fft_size", "start_s", "gestures"]
    if isinstance(score, dict) and "attacks" in score:
        fields.append("attacks")
    keys(score, fields, "score")
    if score["format"] != "spectral-still/1":
        raise InputError("unsupported score format")
    if not isinstance(score["title"], str) or not score["title"].strip():
        raise InputError("score title must be nonempty text")
    size = score["fft_size"]
    if type(size) is not int or size not in (128, 256, 512, 1024, 2048, 4096, 8192):
        raise InputError("fft_size must be a power of two from 128 to 8192")
    def source_frame(value):
        frame = decimal_value(value, "source time", 80_000_000) * rate
        if frame > count:
            raise InputError(f"source time {value} exceeds the WAV duration ({count}/{rate} s)")
        return frame

    current = source_frame(score["start_s"])
    if not isinstance(score["gestures"], list) or not 1 <= len(score["gestures"]) <= 10000:
        raise InputError("score needs 1–10000 gestures")
    total_seconds = Fraction(0)
    # A marked transient is removed from the spectral bed and travels as a short
    # original-speed event each time the source path arrives at or crosses it.
    attacks = compile_attacks(score.get("attacks", []), rate, count)
    placements = []
    rows, ids = [], set()
    start = 0
    for gesture in score["gestures"]:
        kind = gesture.get("type") if isinstance(gesture, dict) else None
        if kind not in ("hold", "glide"):
            raise InputError("gesture type must be hold or glide")
        fields = ["id", "type", "duration_s"] + (["to_s"] if kind == "glide" else [])
        keys(gesture, fields, "gesture")
        name = gesture["id"]
        if not isinstance(name, str) or not name.strip() or name in ids:
            raise InputError("each gesture needs a unique nonempty text id")
        ids.add(name)
        dest = source_frame(gesture["to_s"]) if kind == "glide" else current
        total_seconds += decimal_value(gesture["duration_s"], "duration_s")
        end = int(total_seconds * rate + Fraction(1, 2))
        if end <= start:
            raise InputError(f"gesture {name} rounds to zero output samples")
        if end > 1_000_000_000:
            raise InputError("output exceeds one billion sample frames")
        rows.append(dict(id=name, type=kind, out_start=start, out_end=end,
                         source_from_frame=float(current), source_to_frame=float(dest)))
        if dest != current:
            for marker in attacks:
                center = marker["source_center"]
                if current < center <= dest or dest <= center < current:
                    mapped = start + (end-start)*(center-current)/(dest-current)
                    placements.append(dict(id=marker["id"], gesture=name,
                                           out_center=int(mapped+Fraction(1,2)),
                                           radius_frames=marker["radius_frames"]))
                    if len(placements) > 100000:
                        raise InputError("score exceeds 100000 attack crossings")
        start, current = end, dest
    placements.sort(key=lambda p: p["out_center"] - p["radius_frames"])
    return Phrase(rows, [r["out_end"] for r in rows], start, attacks, placements)


def compile_attacks(markers, rate, frames):
    if not isinstance(markers,list) or len(markers)>128:
        raise InputError("attacks must be a list of up to 128 markers")
    attacks, names = [], set()
    for marker in markers:
        keys(marker, ("id", "at_s", "radius_s"), "attack")
        name = marker["id"]
        if not isinstance(name,str) or not name.strip() or name in names:
            raise InputError("each attack needs a unique nonempty id")
        names.add(name)
        center = int(decimal_value(marker["at_s"], "attack at_s", 80_000_000)*rate+Fraction(1,2))
        radius = int(decimal_value(marker["radius_s"], "attack radius_s", 1)*rate+Fraction(1,2))
        if radius < 1 or center-radius < 0 or center+radius >= frames:
            raise InputError(f"attack {name} requires a nonempty window inside the WAV")
        attacks.append(dict(id=name, source_center=center, radius_frames=radius))
    attacks.sort(key=lambda m:m["source_center"])
    for left,right in zip(attacks,attacks[1:]):
        if left["source_center"]+left["radius_frames"] >= right["source_center"]-right["radius_frames"]:
            raise InputError("attack windows overlap")
    return attacks


def spectral_blocks(signal, phrase, size):
    """Emit normalized OLA hops using a bounded analysis cache and two rolling windows."""
    hop = size//4
    win = np.hanning(size+1)[:-1]
    win2 = win * win
    omega = np.arange(size//2 + 1) * (2*np.pi*hop/size)

    @lru_cache(maxsize=12)
    def spectrum(index):
        left = index*hop-size//2
        lo, hi = max(0, left), min(len(signal), left+size)
        frame = np.zeros(size)
        if hi > lo:
            frame[lo-left:hi-left] = signal[lo:hi]
        return np.fft.rfft(frame*win)

    @lru_cache(maxsize=12)
    def velocity(index):
        # Remove expected bin rotation before wrapping the residual to [-pi, pi].
        residual = np.angle(spectrum(index+1)*spectrum(index).conj()*np.exp(-1j*omega))
        return omega + residual

    buffer, norm = np.zeros(size), np.zeros(size)
    phase = None
    last_center = ((phrase.total-1+size//2)//hop)*hop
    for center in range(0, last_center+1, hop):
        frame_pos = phrase.position(center) / hop
        index = math.floor(frame_pos)
        mix = frame_pos-index
        spec = spectrum(index)
        amp = abs(spec)*(1-mix) + abs(spectrum(index+1))*mix
        if phase is None:
            phase = np.angle(spec) + velocity(index)*mix
        frame = np.fft.irfft(amp*np.exp(1j*phase), n=size)
        buffer += frame*win
        norm += win2
        offset = center-size//2
        lo, hi = max(0, -offset), min(hop, phrase.total-offset)
        if hi > lo:
            yield buffer[lo:hi]/norm[lo:hi]
        buffer[:-hop], norm[:-hop] = buffer[hop:], norm[hop:]
        buffer[-hop:], norm[-hop:] = 0.0, 0.0
        inc = velocity(index)*(1-mix) + velocity(index+1)*mix
        phase = np.remainder(phase + inc, 2*np.pi)


def synthesis(signal, phrase, size):
    if not phrase.attacks:
        yield from spectral_blocks(signal, phrase, size)
        return

    bed = signal.copy()
    grains = {}
    for marker in phrase.attacks:
        center, radius = marker["source_center"], marker["radius_frames"]
        region = slice(center-radius, center+radius+1)
        # Unity at the marked center, zero with zero slope at both edges.
        window = np.hanning(2*radius+1)
        grain = signal[region]*window
        grains[marker["id"]] = grain
        bed[region] -= grain

    pending = iter(phrase.placements)
    upcoming = next(pending, None)
    active = []
    pos = 0
    for block in spectral_blocks(bed, phrase, size):
        end = pos + len(block)
        while upcoming is not None and upcoming["out_center"]-upcoming["radius_frames"] < end:
            left = upcoming["out_center"]-upcoming["radius_frames"]
            grain = grains[upcoming["id"]]
            active.append((left, left+len(grain), grain))
            upcoming = next(pending, None)
        for left, right, grain in active:
            lo, hi = max(pos,left), min(end,right)
            if hi > lo:
                block[lo-pos:hi-pos] += grain[lo-left:hi-left]
        active = [event for event in active if event[1]>end]
        yield block
        pos = end


def unique_destination(inputs, outputs):
    paths = [Path(p).resolve() for p in outputs]
    if len(set(paths)) != len(paths) or set(paths).intersection(Path(p).resolve() for p in inputs):
        raise InputError("output paths must differ from inputs and each other")
    for path in paths:
        if path.exists():
            raise InputError(f"destination exists: {path.name}. Choose a fresh output path")
        if not path.parent.is_dir():
            raise InputError(f"missing output directory: {path.parent}")


def temp_path(stack, dest):
    handle = tempfile.NamedTemporaryFile(dir=Path(dest).parent, delete=False)
    handle.close()
    path = Path(handle.name)
    stack.callback(path.unlink, missing_ok=True)
    return path


def json_text(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+"\n"


def publish(pairs):
    # Hard links atomically claim new names, including under competing render processes.
    linked = []
    try:
        for private, public in pairs:
            os.link(private, public)
            linked.append((private, public))
    except OSError:
        for private, public in linked:
            if Path(public).exists() and os.path.samefile(private, public):
                Path(public).unlink()
        raise


def write_score(path, score, inputs):
    unique_destination(inputs, [path])
    with ExitStack() as stack:
        private = temp_path(stack, path)
        private.write_text(json_text(score), encoding="utf-8")
        publish([(private, path)])


def render(source, score_path, output, ledger):
    unique_destination([source, score_path], [output, ledger])
    source_hash = sha256(source)
    score_bytes = Path(score_path).read_bytes()
    score = score_json(score_bytes)
    signal, info = read_pcm(source)
    if sha256(source) != source_hash:
        raise InputError("source changed during decoding")
    rate = info["sample_rate"]
    phrase = compile_score(score, rate, len(signal))
    with ExitStack() as stack:
        scratch = stack.enter_context(tempfile.TemporaryFile(dir=Path(output).parent))
        wav_path, ledger_path = temp_path(stack, output), temp_path(stack, ledger)
        peak, n = 0.0, 0
        for block in synthesis(signal, phrase, score["fft_size"]):
            n += len(block)
            peak = max(peak, float(np.max(abs(block))))
            scratch.write(block.astype("<f4").tobytes())
        if n != phrase.total:
            raise RuntimeError("synthesis frame count mismatch")
        gain = min(1.0, (32767/32768)/peak) if peak else 1.0
        scratch.seek(0)
        with wave.open(str(wav_path), "wb") as writer:
            writer.setparams((1, 2, rate, n, "NONE", "not compressed"))
            while raw := scratch.read(4*65536):
                block = np.frombuffer(raw, dtype="<f4").astype(np.float64)
                words = np.clip(np.rint(block*gain*32768), -32768, 32767)
                writer.writeframesraw(words.astype("<i2").tobytes())
        record = dict(format="spectral-still/ledger-1", title=score["title"], **info,
                      fft_size=score["fft_size"], hop=score["fft_size"]//4,
                      source_sha256=source_hash, score_sha256=hashlib.sha256(score_bytes).hexdigest(),
                      output_sha256=sha256(wav_path), output_frames=n, pre_gain_peak=peak,
                      output_gain=gain, gestures=phrase.gestures)
        if phrase.attacks:
            record.update(attacks=phrase.attacks, attack_placements=phrase.placements)
        ledger_path.write_text(json_text(record), encoding="utf-8")
        publish([(wav_path, output), (ledger_path, ledger)])
    return record


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    inspect = commands.add_parser("inspect", help="measure WAV duration, format, peak and RMS")
    inspect.add_argument("wav", type=Path)
    new = commands.add_parser("new", help="write an editable three-gesture score for a WAV")
    new.add_argument("wav", type=Path)
    new.add_argument("score", type=Path)
    edit = commands.add_parser("edit", help="save a new revision with one gesture retimed or redirected")
    edit.add_argument("wav", type=Path)
    edit.add_argument("score", type=Path)
    edit.add_argument("gesture_id")
    edit.add_argument("revision", type=Path)
    edit.add_argument("--duration", metavar="SECONDS")
    edit.add_argument("--to", metavar="SOURCE_SECONDS", help="change a glide destination")
    run = commands.add_parser("render", help="export a new mono WAV and an adjacent .ledger.json")
    run.add_argument("wav", type=Path)
    run.add_argument("score", type=Path)
    run.add_argument("output", type=Path)
    run.add_argument("--ledger", type=Path)
    opts = parser.parse_args(args)
    try:
        if opts.cmd == "render":
            ledger = opts.ledger or opts.output.with_suffix(".ledger.json")
            record = render(opts.wav, opts.score, opts.output, ledger)
            print(f"{opts.output}   {record['output_frames']} frames @ {record['sample_rate']} Hz\n{ledger}")
        elif opts.cmd == "inspect":
            signal, info = read_pcm(opts.wav)
            info.update(mono_peak=float(np.max(abs(signal))),
                        mono_rms=float(np.sqrt(np.mean(np.square(signal, dtype=np.float64)))))
            print(json_text(info), end="")
        elif opts.cmd == "new":
            _, info = read_pcm(opts.wav)
            # Use interior source positions, including on single-frame recordings.
            extent = Decimal(info["source_frames"])/info["sample_rate"]
            score = dict(format="spectral-still/1", title=opts.wav.stem,
                         fft_size=1024, start_s=str(extent/4), gestures=[
                             dict(id="open", type="hold", duration_s=1),
                             dict(id="move", type="glide", duration_s=2, to_s=str(extent/2)),
                             dict(id="settle", type="hold", duration_s=1)])
            compile_score(score, info["sample_rate"], info["source_frames"])
            write_score(opts.score, score, [opts.wav])
        else:
            _, info = read_pcm(opts.wav)
            score = score_json(opts.score.read_bytes())
            compile_score(score, info["sample_rate"], info["source_frames"])
            gesture = next((g for g in score["gestures"] if g["id"] == opts.gesture_id), None)
            if gesture is None:
                raise InputError(f"unknown gesture id: {opts.gesture_id}")
            if opts.duration is None and opts.to is None:
                raise InputError("edit needs --duration or --to")
            if opts.duration is not None:
                gesture["duration_s"] = opts.duration
            if opts.to is not None:
                if gesture["type"] != "glide":
                    raise InputError("--to applies only to glides")
                gesture["to_s"] = opts.to
            compile_score(score, info["sample_rate"], info["source_frames"])
            write_score(opts.revision, score, [opts.wav, opts.score])
        return 0
    except (InputError, OSError, wave.Error, EOFError, UnicodeError, json.JSONDecodeError) as exc:
        parser.exit(2, f"spectral-still: {exc or 'invalid or incomplete input'}\n")


if __name__ == "__main__":
    sys.exit(main())
