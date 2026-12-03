"""Tilt score → baffle contact ledger → stereo close-miked percussion."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave

from listening import draw_score, validate_labels

import numpy as np
from scipy import signal

RATE = 44100
TICK = 240
# Positions along one imaginary tube. End stops count as contact surfaces.
STATIONS = np.array([0, .046, .105, .16, .225, .288, .344, .402, .47,
                     .547, .61, .684, .745, .802, .87, .93, 1.0])
LAST = len(STATIONS) - 1
HEADER = "sample\tgrain\tstation\tdirection\tstrength"


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def check_score(s):
    if not isinstance(s, dict):
        raise ValueError("score must be an object")
    if not number(s.get("duration")) or not .1 <= s["duration"] <= 180:
        raise ValueError("duration must be 0.1 to 180 seconds")
    if type(s.get("grains")) is not int or not 1 <= s["grains"] <= 128:
        raise ValueError("grains must be an integer from 1 to 128")
    if type(s.get("seed")) is not int or not 0 <= s["seed"] < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    gesture = s.get("gesture")
    if not isinstance(gesture, list) or len(gesture) < 2:
        raise ValueError("gesture requires at least two [seconds, degrees] points")
    prev = -1
    for p in gesture:
        if (not isinstance(p, list) or len(p) != 2 or not all(map(number, p))
                or not 0 <= p[0] <= s["duration"] or p[0] <= prev or abs(p[1]) > 90):
            raise ValueError("gesture requires increasing times and angles within ±90°")
        prev = p[0]
    if gesture[0][0] != 0 or gesture[-1][0] != s["duration"]:
        raise ValueError("gesture must cover 0 through duration")
    validate_labels(s)
    return s


def simulate(s, start=None, reset_at_tick=None):
    """Second-order lossy sliding, with static friction and finite contact dwell."""
    check_score(s)
    n = s["grains"]
    rng = np.random.default_rng(s["seed"])
    x = rng.uniform(.008, .044, n) if start is None else np.full(n, start, float)
    v, rest = np.zeros(n), np.zeros(n)
    friction = rng.uniform(.085, .30, n)
    mass = rng.uniform(.75, 1.25, n)
    wt = rng.uniform(.48, 1.52, n)
    times, angles = np.asarray(s["gesture"]).T
    hits = []
    dt = 1 / TICK
    for tick in range(math.ceil(s["duration"] * TICK)):
        if tick == reset_at_tick:
            # Experimental counterfactual: keep particle identities and RNG
            # stream, but discard their locations, velocities and dwell.
            if start is None:
                raise ValueError("the reset experiment needs an explicit starting position")
            x.fill(start)
            v.fill(0)
            rest.fill(0)
        t = tick * dt
        tilt = math.sin(math.radians(np.interp(t + .5 * dt, times, angles)))
        rest -= dt
        # Sliding friction reduces the available drive even after reversal.
        drive = np.sign(tilt) * np.maximum(0, abs(tilt) - friction)
        v = np.where(rest <= 0, .989 * v + (5.4 * drive * dt), 0)
        candidate = x + v * dt
        direction = np.sign(v).astype(int)
        # At a contact, depart toward the adjacent obstacle in the direction
        # of travel. Closed ends absorb all outward motion.
        v[((x == 0) & (direction < 0)) | ((x == 1) & (direction > 0))] = 0
        target = np.where(direction > 0, np.searchsorted(STATIONS, x, side="right"),
                          np.searchsorted(STATIONS, x, side="left") - 1)
        keep = (target >= 0) & (target <= LAST) & (v != 0)
        dest = STATIONS[np.clip(target, 0, LAST)]
        contact = keep & ((candidate - dest) * direction >= 0)
        for grain in np.flatnonzero(contact):
            station = int(target[grain])
            frac = (dest[grain] - x[grain]) / (v[grain] * dt)
            sample = round((t + frac * dt) * RATE)
            if sample >= round(s["duration"] * RATE):
                continue
            speed = abs(v[grain])
            strength = max(1, min(65535, round(50000 * mass[grain] * speed)))
            hits.append((sample, int(grain), station, int(direction[grain]), strength))
            cap = station in (0, LAST)
            rest[grain] = wt[grain] * rng.uniform(.013, .095) * (1.3 - abs(tilt))
            # Some glancing contacts carry momentum through a baffle.
            if not cap and (station + grain) % 4 == 0:
                v[grain] *= .63
                rest[grain] = 0
            else:
                v[grain] = 0
        x = np.where(contact, dest, np.clip(candidate, 0, 1))
    return sorted(hits)


def write_ledger(path, s, hits):
    meta = dict(format="tilt-rain/1", rate=RATE, frames=round(RATE*s["duration"]),
                seed=s["seed"], grains=s["grains"])
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(meta) + "\n" + HEADER + "\n")
        for event in hits:
            f.write("\t".join(map(str, event)) + "\n")


def read_ledger(path):
    with path.open(encoding="utf-8") as f:
        meta = json.loads(f.readline())
        if (not isinstance(meta, dict) or meta.get("format") != "tilt-rain/1"
                or meta.get("rate") != RATE or type(meta.get("frames")) is not int
                or not 1 <= meta["frames"] <= 180 * RATE
                or type(meta.get("grains")) is not int or not 1 <= meta["grains"] <= 128
                or type(meta.get("seed")) is not int or not 0 <= meta["seed"] < 2**32
                or f.readline().rstrip() != HEADER):
            raise ValueError("unrecognized ledger header")
        hits = []
        prev = -1
        for row, line in enumerate(f, 3):
            try:
                sample, grain, stat, sign, power = map(int, line.split())
                if not (prev <= sample and 0 <= sample < meta["frames"] and
                        0 <= grain < meta["grains"] and 0 <= stat <= LAST and
                        sign in (-1, 1) and 1 <= power <= 65535):
                    raise ValueError()
            except ValueError:
                raise ValueError(f"invalid contact at ledger row {row}") from None
            prev = sample
            hits.append((sample, grain, stat, sign, power))
    return meta, hits


def impulse(station, variant, direction, seed):
    """A grain transient and a short dispersive tube response at one station."""
    rng = np.random.default_rng([seed, station, variant, direction + 1])
    cap = station in (0, LAST)
    t = np.arange(round((.34 if cap else .105) * RATE)) / RATE
    # A darker plug at the left end and a lighter one at the right. The
    # baffle pitches spiral upward and fold back down the second half.
    intervals = [0, 7, 2, 10, 5, 12, 7, 14, 12, 5, 10, 2, 7, 0, 5, 2, 7]
    f = (137 if cap else 418) * 2 ** (intervals[station]/12)
    f *= 1 + rng.uniform(-.011, .011)
    ring = np.zeros(len(t))
    for ratio, gain, decay in [(1, .82, .066), (2.71, .32, .031), (4.17, .15, .019)]:
        ring += gain * np.sin(2*np.pi*ratio*f*t) * np.exp(-t/(decay*(1 if cap else .34)))
    bright = signal.sosfilt(signal.butter(2, [1000 + 110*variant, 7200 + 100*variant],
                                          btype="bandpass", fs=RATE, output="sos"),
                           rng.standard_normal(len(t)))
    hiss = bright * np.exp(-t / (.0037 + variant*.0008))
    attack = 1 - np.exp(-t / .00023)
    return attack * ((.75 if cap else .36)*ring + (.48 if cap else .98)*hiss)


def room_bus(meta, hits):
    frames = meta["frames"]
    mix = np.zeros((frames + 16000, 2))
    kernels = {}
    for sample, grain, station, direction, power in hits:
        variant = grain % 7
        key = (station, variant, direction)
        if key not in kernels:
            kernels[key] = impulse(*key, meta["seed"])
        kernel = kernels[key]
        # Left/right mics lie along the tube. Close strikes arrive earlier.
        pan = .10 + .80*STATIONS[station] + .018*(variant-3)
        angle = pan*math.pi/2
        gain = (power/50000)**1.22 * (.76 + .08*variant)
        for ch, amp, distance in [(0, math.cos(angle), pan), (1, math.sin(angle), 1-pan)]:
            k = sample + round(.00073*RATE*distance)
            mix[k:k+len(kernel), ch] += gain*amp*kernel
    dry = mix[:frames]
    master = dry.copy()
    for delay, level in [(.017, .10), (.031, .07), (.056, .047), (.089, .025)]:
        shift = round(delay*RATE)
        if shift < frames:
            master[shift:] += level*dry[:-shift, ::-1]
    return master


def master_bus(bus, with_transfer=False):
    """Return master PCM; optionally retain its per-sample shared stem gain."""
    scale = np.max(np.abs(bus))
    if scale:
        pre_gain = 2.05 / scale
        shaped = np.tanh(2.05 * bus / scale)
        post_gain = .81 / np.max(np.abs(shaped))
        shaped *= post_gain
    else:
        pre_gain = post_gain = 1.
        shaped = np.zeros_like(bus)
    fade = min(len(bus), round(.035*RATE))
    envelope = np.linspace(1, 0, fade)[:, None]
    if with_transfer:
        # At exact cancellation use the derivative of tanh at zero.
        gain = np.full_like(bus, pre_gain * post_gain)
        np.divide(shaped, bus, out=gain, where=bus != 0)
        gain[-fade:] *= envelope
    shaped[-fade:] *= envelope
    pcm = np.rint(shaped * 32767).astype("<i2")
    return (pcm, gain) if with_transfer else pcm


def stereo(meta, hits):
    return master_bus(room_bus(meta, hits))


def write_stems(path, meta, hits, ext):
    """Split the mastered event mix into end plugs and interior baffles."""
    path.mkdir()
    bus = room_bus(meta, hits)
    pcm, gain = master_bus(bus, with_transfer=True)
    caps = room_bus(meta, [h for h in hits if h[2] in (0, LAST)])
    cap_units = caps * gain * 32767
    # Tie quantization to the released master when only caps are sounding.
    cap_only = bus == caps
    cap_units[cap_only] = pcm[cap_only]
    del caps, gain, bus
    max_units = max(1, np.max(np.abs(cap_units)), np.max(np.abs(pcm - cap_units)))
    # 256 substeps per 16-bit LSB is unity 24-bit gain. Make both stems
    # quieter together only if cancellation would overshoot 24-bit storage.
    step = 256
    while max_units * step >= 8388607:
        step //= 2
        if step == 0:
            raise ValueError("stem dynamic range exceeds 24-bit PCM")
    caps24 = np.rint(cap_units * step).astype(np.int32)
    baffles24 = pcm.astype(np.int32)*step - caps24
    for name, data in [("caps",caps24),("baffles",baffles24)]:
        write_pcm24(path/(name+"."+ext), data)
    info = dict(format="tilt-rain/stems-1", rate=RATE, frames=len(pcm),
                stem_bits=24, master_bits=16, stem_codes_per_master_code=step,
                sum_gain=256/step, domain="shared post-saturation gain, reflections and fade included",
                reconstruct="(caps24 + baffles24) / stem_codes_per_master_code = master16")
    (path/"mix.json").write_text(json.dumps(info, indent=2)+"\n", encoding="utf-8")
    return pcm


def write_pcm24(path, data):
    # Convert signed ints to little-endian packed 24-bit PCM.
    packed = data.astype("<i4",copy=False).view(np.uint8).reshape(-1,4)[:,:3].tobytes()
    if path.suffix == ".wav":
        with wave.open(str(path), "wb") as f:
            f.setparams((2,3,RATE,0,"NONE","not compressed"))
            f.writeframes(packed)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s24le", "-ar", str(RATE),
                        "-ac","2","-i","pipe:0","-f","flac",str(path)],input=packed,check=True)


def write_audio(path, pcm):
    if path.suffix.lower() == ".flac":
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar",
                        str(RATE), "-ac", "2", "-i", "pipe:0", "-f", "flac", str(path)],
                       input=pcm.tobytes(), check=True)
    elif path.suffix.lower() == ".wav":
        with wave.open(str(path), "wb") as f:
            f.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            f.writeframes(pcm.tobytes())
    else:
        raise ValueError("audio output must end in .wav or .flac")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    r = sub.add_parser("perform", help="render a gesture score into a new directory")
    r.add_argument("score", type=Path)
    r.add_argument("output_dir", type=Path)
    r.add_argument("--format", default="flac", choices=["flac", "wav"])
    r = sub.add_parser("replay", help="play a contact ledger into a FLAC or WAV file")
    r.add_argument("ledger", type=Path)
    r.add_argument("audio", type=Path)
    r = sub.add_parser("stems", help="rebuild both aligned 24-bit stem files from a ledger")
    r.add_argument("ledger", type=Path)
    r.add_argument("output_dir", type=Path)
    r.add_argument("--format", default="flac", choices=["flac", "wav"])
    a = cli.parse_args(argv)
    try:
        if a.action == "perform":
            if a.output_dir.exists():
                raise ValueError("output directory already exists; choose a new directory")
            s = check_score(json.loads(a.score.read_text(encoding="utf-8")))
            hits = simulate(s)
            with tempfile.TemporaryDirectory(dir=a.output_dir.parent) as tmp:
                take = Path(tmp)/"take"
                take.mkdir()
                ledger = take/"contacts.tsv"
                write_ledger(ledger, s, hits)
                meta, contacts = read_ledger(ledger)
                master = write_stems(take/"stems", meta, contacts, a.format)
                write_audio(take/("suite." + a.format), master)
                draw_score(s, hits, RATE, LAST, take/"listening-score.png")
                (take/"score.json").write_text(json.dumps(s, ensure_ascii=False, indent=2)+"\n",
                                              encoding="utf-8")
                take.rename(a.output_dir)
            print(f"{len(hits)} contacts → {a.output_dir}")
        elif a.action == "stems":
            if a.output_dir.exists():
                raise ValueError("output directory already exists; choose a new directory")
            meta, hits = read_ledger(a.ledger)
            with tempfile.TemporaryDirectory(dir=a.output_dir.parent) as tmp:
                part = Path(tmp)/"stems"
                write_stems(part, meta, hits, a.format)
                part.rename(a.output_dir)
            print(f"{len(hits)} contacts → {a.output_dir}")
        else:
            meta, hits = read_ledger(a.ledger)
            if a.audio.exists():
                raise ValueError("audio output already exists; choose a new filename")
            with tempfile.TemporaryDirectory(dir=a.audio.parent) as tmp:
                dest = Path(tmp)/("replay" + a.audio.suffix)
                write_audio(dest, stereo(meta, hits))
                dest.rename(a.audio)
            print(f"{len(hits)} contacts → {a.audio}")
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        cli.exit(2, f"error: {e}\n")


if __name__ == "__main__":
    main()
