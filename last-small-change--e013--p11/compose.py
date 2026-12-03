"""Render the score into aligned, lossless stereo voices."""
import argparse
import csv
import json
import math
from pathlib import Path
import subprocess

import numpy as np


VOICES = ("contact", "resonance", "friction")


def clock(scene, rate):
    n = scene["steps"]
    fraction = np.arange(n + 1) / n
    times = scene["stop"] - (scene["stop"] - scene["start"]) * (1 - fraction) ** scene["power"]
    return np.rint(times * rate).astype(int)


def make_events(score):
    rate = score["rate"]
    rows = []
    for number, scene in enumerate(score["scenes"], 1):
        frames = clock(scene, rate)
        for index, frame in enumerate(frames):
            u = index / scene["steps"]
            orbit = scene["orbit"] * (1-u) * math.sin(index * 1.62)
            pan = (1-u) * scene["pan_from"] + u * scene["pan_to"] + orbit
            amp = scene["spin_gain"] * (.98 - .57*u + .09*math.cos(index * 2.24))
            is_seat = index == scene["steps"]
            rows.append((frame, number, "seat" if is_seat else "rim", index, pan,
                         scene["spin_gain"] * .89 if is_seat else amp, u))
    for entry in score["touches"]:
        rows.append((round(rate * entry["time"]), entry["scene"], entry["kind"],
                     -1, entry["pan"], entry["amp"], 0))
    return sorted(rows)


def project(voice, at, mono, pan, gain=1):
    length = min(len(mono), len(voice)-at)
    if length <= 0:
        return
    angle = np.clip((pan+1) * np.pi/4, 0, np.pi/2)
    target = voice[at:at+length]
    target[:, 0] += gain * mono[:length] * np.cos(angle)
    target[:, 1] += gain * mono[:length] * np.sin(angle)


def resonance(t, modes, rng, damping, detune=1):
    y = np.zeros_like(t)
    for hz, weight, decay in modes:
        frequency = hz * detune * rng.uniform(.998, 1.002)
        y += weight * np.sin(2*np.pi*frequency*t) * np.exp(-t / (decay*damping))
    return y


def hit(voices, row, scene, rate, rng):
    at, _, kind, _, pan, amp, progress = row
    # A narrow-band edge and short granular click have different attack colours.
    grain_size = round(rate * .0026)
    grain_t = np.arange(grain_size) / rate
    noise = rng.uniform(-1, 1, grain_size)
    edge = .50 * np.diff(noise, prepend=0)
    edge += .43 * np.sin(2*np.pi*scene["coin_modes"][0][0]*1.9*grain_t)
    edge *= np.exp(-grain_t/.00060) * np.sin(np.linspace(0, np.pi, grain_size))**.42
    project(voices["contact"], at, edge, pan, amp*.71)
    # The rim damps the body increasingly as it lies flatter; the seat excites the table.
    seat = kind == "seat"
    body_damping = .48 if seat else 1-.68*progress
    t = np.arange(round(.72*rate)) / rate
    body = resonance(t, scene["table_modes"], rng, body_damping)
    coin = resonance(t, scene["coin_modes"], rng, body_damping, 1+.013*progress)
    strike = body * (.82 if seat else .53) + coin * scene["ring"] * (.32 if seat else .92)
    strike *= np.minimum(1, t/.0007) * np.minimum(1, (.72-t)/.03)
    project(voices["resonance"], at, strike, pan*.84, amp)
    # Table-borne early reflections are short, opposite-side, and slightly off axis.
    for delay, rel, reflected_pan in ((.0129,.55,-pan*.71), (.0307,.27,pan*.31)):
        project(voices["resonance"], at+round(rate*delay), strike,
                reflected_pan, amp*rel*scene["shadow"])


def drag(voice, scene, rate, rng):
    start, stop = (round(scene[key]*rate) for key in ("start","stop"))
    t = np.arange(stop-start) / rate
    x = t / (scene["stop"] - scene["start"])
    phase = scene["steps"] * (1 - (1-x)**(1/scene["power"]))
    # Grain opens under each orbit and joins into a soft continuous rasp near the seat.
    noise = rng.normal(0, .72, len(t))
    smoothed = np.convolve(noise, [.14, .23, .26, .23, .14], mode="same")
    texture = smoothed - np.roll(smoothed, 5)
    contour = .16 + .75 * (.5 + .5*np.cos(2*np.pi*phase-.7))**2
    contour *= np.minimum(1, t/.09) * np.minimum(1, (1-x)*len(t)/(.005*rate))
    tone = np.sin(2*np.pi*scene["table_modes"][0][0]*t + .4*np.sin(2*np.pi*phase))
    signal = scene["grit"] * (.20*texture + .016*tone) * contour * (.70+.30*x)
    pan = scene["pan_from"]*(1-x) + scene["pan_to"]*x
    project(voice, start, signal, pan)


def flac(path, samples, rate):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(rate),
                    "-ac", "2", "-i", "pipe:0", "-map_metadata", "-1",
                    "-c:a", "flac", "-compression_level", "8", str(path)],
                   input=samples.astype("<i2").tobytes(), check=True)


def render(score_path, output):
    score = json.loads(score_path.read_text())
    rate = score["rate"]
    n = round(rate*score["duration"])
    output.mkdir(parents=True, exist_ok=True)
    (output/"stems").mkdir(exist_ok=True)
    voices = {name: np.zeros((n, 2)) for name in VOICES}
    rows = make_events(score)
    rng = np.random.default_rng(score["seed"])
    for row in rows:
        hit(voices, row, score["scenes"][row[1]-1], rate, rng)
    for scene in score["scenes"]:
        drag(voices["friction"], scene, rate, rng)
    peak = max(np.abs(sum(voices.values())).max(), *(np.abs(v).max() for v in voices.values()))
    scale = 28000/peak
    total = np.zeros((n,2), np.int32)
    for name, voice in voices.items():
        pcm = np.rint(voice * scale).astype(np.int16)
        flac(output/"stems"/(name+".flac"), pcm, rate)
        total += pcm
    assert np.abs(total).max() < 32767
    flac(output/"last-small-change.flac", total, rate)
    with (output/"events.csv").open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["frame","seconds","scene","kind","spin_index","pan","strength"])
        for frame, scene, kind, idx, pan, strength, _ in rows:
            out.writerow([frame, f"{frame/rate:.8f}", scene, kind, idx, f"{pan:.6f}", f"{strength:.6f}"])
    print(f"{len(rows)} scored attacks; {n} stereo frames per voice; peak {np.abs(total).max()}/32768")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, default=Path("score.json"))
    parser.add_argument("--out", type=Path, default=Path("audio"))
    args = parser.parse_args()
    render(args.score, args.out)
