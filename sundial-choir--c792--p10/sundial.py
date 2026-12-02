#!/usr/bin/env python3
"""Sundial Choir · a reproducible three-movement bell canon."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import tempfile
import wave

import numpy as np


# Roots are MIDI notes. The rhythmic weights give each row an asymmetric gait.
MOVEMENTS = {
    "dawn": dict(title="I. First shadow", root=62, scale=[0, 3, 5, 7, 10],
                 motif=[0, 1, 3, 4, 2], weights=[2, 1, 1, 2, 2], unit=.27,
                 gap=.38, delay=.675, material="bronze", voices=[(0, 0, -.44, .82), (1, 12, .57, .44)],
                 text="One stroke draws a long shadow. The right, higher answer repeats its outline."),
    "noon": dict(title="II. The dial at noon", root=62, scale=[0, 2, 3, 5, 7, 9, 10],
                 motif=[0, 4, 1, 5, 2, 6, 3], weights=[2, 1, 1, 2, 1, 1, 2], unit=.135,
                 gap=.16, delay=.3375, material="silver", voices=[(0, 0, -.56, .76), (1, 12, .62, .36), (3, -12, -.02, .39)],
                 text="Three hands cross. Follow the high answer to the right and the slower-sounding low reply in the centre."),
    "vesper": dict(title="III. Afterimage", root=50, scale=[0, 5, 7],
                   motif=[0, 2, 1], weights=[3, 2, 3], unit=.33,
                   gap=.48, delay=1.155, material="copper", voices=[(0, 0, -.33, .68), (1, 12, .46, .31)],
                   text="The dial passes into shade. Increasing spaces, a low answer to the suite, then a final D suspended under its octave."),
}

# (ratio to scored pitch, initial amplitude, time to -60 dB in seconds).
# Individual members of each bell set receive a mild rim stretch below.
METALS = {
    "bronze": [(0.501,.56,2.8),(1,.80,2.15),(1.197,.29,1.42),(1.497,.12,1.05),(2.003,.60,1.18),(2.988,.22,.79),(4.164,.19,.52),(5.528,.12,.32)],
    "silver": [(0.507,.30,1.65),(1,.63,1.45),(1.208,.31,1.08),(1.49,.18,.84),(2.014,.69,.94),(3.075,.40,.64),(4.316,.24,.48),(5.76,.19,.27)],
    "copper": [(0.496,.75,3.45),(1,.72,2.7),(1.176,.23,1.78),(1.507,.12,1.49),(1.998,.34,1.33),(2.879,.21,.99),(3.97,.13,.81),(5.283,.08,.51)],
}
RATE = 24000
COLUMNS = ("id", "movement", "row", "position", "bell", "voice", "source",
           "start_frame", "midi", "gain", "pan", "metal")


def make_rows(movement, seed):
    """One prime-length relabelling orbit; successor[x] gives the next bell."""
    spec = MOVEMENTS[movement]
    cycle = list(range(len(spec["scale"])))
    random.Random(f"sundial-1/{seed}/{movement}").shuffle(cycle)
    successor = dict(zip(cycle, cycle[1:] + cycle[:1]))
    row = spec["motif"].copy()
    rows = []
    for _ in cycle:
        rows.append(row)
        row = [successor[bell] for bell in row]
    return cycle, rows


def score(seed, selected, rate):
    sections, strikes = [], []
    start = .1
    for name in MOVEMENTS if selected == "suite" else [selected]:
        spec = MOVEMENTS[name]
        cycle, rows = make_rows(name, seed)
        section = dict(name=name, start_frame=round(start * rate), cycle=cycle, rows=rows)
        sections.append(section)
        clock = start
        for r, row in enumerate(rows):
            # Minute at noon swells toward the middle. Vesper broadens every row.
            progress = r / (len(rows) - 1)
            scale_time = 1 + .36 * progress if name == "vesper" else 1
            swell = .73 + .27 * math.sin(math.pi * progress) if name == "noon" else 1 - .13 * progress
            for pos, bell in enumerate(row):
                source = f"{name}.{r+1}.{pos+1}.1"
                for v, (lag, transpose, pan, gain) in enumerate(spec["voices"], start=1):
                    strikes.append(dict(id=f"{name}.{r+1}.{pos+1}.{v}", movement=name,
                        row=r+1, position=pos+1, bell=bell, voice=v, source=source,
                        start_frame=round(clock*rate) + round(lag*spec["delay"]*rate),
                        midi=spec["root"]+spec["scale"][bell]+transpose,
                        gain=round(gain * swell * (1 if pos == 0 else .84), 6),
                        pan=pan, metal=spec["material"]))
                clock += spec["weights"][pos] * spec["unit"] * scale_time
            clock += spec["gap"]
        if name == "vesper":
            # Stand apart from the orbit; colour the cadence by repeating its tonic at the octave.
            for v, (offset, midi, pan, gain) in enumerate([(0, 50, 0, .74), (.62, 62, .14, .35)], start=1):
                strikes.append(dict(id=f"vesper.coda.{v}", movement=name, row=0, position=0,
                    bell=0, voice=v, source="vesper.coda.1", start_frame=round((clock+offset)*rate),
                    midi=midi, gain=gain, pan=pan, metal="copper"))
        section["last_onset_frame"] = max(e["start_frame"] for e in strikes if e["movement"] == name)
        start = section["last_onset_frame"] / rate + 2.0
    return sections, sorted(strikes, key=lambda e: (e["start_frame"], e["id"]))


def modal_parameters(metal, bell):
    return [(ratio*(1+.0015*bell*max(0,k-3)), amp*(1+.012*bell*k),
             decay/(1 + .023*bell)) for k,(ratio,amp,decay) in enumerate(METALS[metal])]


def ring(metal, bell, midi, rate):
    modes = modal_parameters(metal, bell)
    t = np.arange(math.ceil(1.16*max(t60 for _,_,t60 in modes)*rate)) / rate
    signal = np.zeros_like(t)
    hz = 440 * 2 ** ((midi - 69) / 12)
    for ratio, weight, decay in modes:
        if hz * ratio >= rate * .48:
            continue
        signal += weight * np.sin(2*math.pi*hz*ratio*t) * np.exp(-math.log(1000)*t/decay)
    signal *= np.minimum(1, t/.0028) * np.minimum(1, (t[-1]-t)/.018)
    return signal


def mix(strikes, rate, with_stems=False):
    cache = {}
    end = 0
    for event in strikes:
        key = (event["metal"], event["bell"], event["midi"])
        if key not in cache:
            cache[key] = ring(*key, rate)
        end = max(end, event["start_frame"] + len(cache[key]))
    taps = [(0, 1, False), (.043, .095, True), (.079, .063, False), (.131, .038, True)]
    shape = (end + round(rate*taps[-1][0]), 2)
    voices = sorted({e["voice"] for e in strikes})
    tracks = {voice: np.zeros(shape) for voice in voices}
    for event in strikes:
        sound = cache[event["metal"], event["bell"], event["midi"]]
        angle = (event["pan"]+1) * math.pi / 4
        channel = (math.cos(angle), math.sin(angle))
        for delay, level, cross in taps:
            start = event["start_frame"] + round(rate*delay)
            target = tracks[event["voice"]][start:start+len(sound)]
            weights = channel[::-1] if cross else channel
            for i in (0, 1):
                target[:,i] += sound * (weights[i] * event["gain"] * level)
    stereo = sum(tracks.values(), start=np.zeros(shape))
    # In an overlapping mix, one voice can exceed the summed waveform. Reserve
    # headroom for both master and solos at one shared gain, in either CLI mode.
    master_peak = float(np.abs(stereo).max())
    solo_peak = max(float(np.abs(track).max()) for track in tracks.values())
    gain = min(.865 / master_peak, .999 / solo_peak)

    def quantize(track):
        return np.rint(track * (gain * 32767)).astype("<i2")

    stems = {voice: quantize(track) for voice, track in tracks.items()} if with_stems else {}
    return quantize(stereo), gain, stems


def pitch_name(midi):
    names = ("C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B")
    return f"{names[midi % 12]}{midi // 12 - 1}"


def write_wav(path, pcm, rate):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())


def write_edition(path, seed, movement, rate, with_stems=False):
    sections, strikes = score(seed, movement, rate)
    pcm, gain, stems = mix(strikes, rate, with_stems)
    write_wav(path/"sundial.wav", pcm, rate)
    stem_files = {}
    if stems:
        directory = path/"stems"
        directory.mkdir()
        names = {1:"leader", 2:"high-answer", 3:"low-answer"}
        for voice, track in stems.items():
            filename = f"stems/{voice}-{names[voice]}.wav"
            write_wav(path/filename, track, rate)
            stem_files[str(voice)] = filename
    with (path/"strikes.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(strikes)
    notes = [f"# Sundial Choir · seed {seed}", "",
             f"Stereo edition at {rate} Hz. Numbers in each row identify bells from low (0) to high. Each row begins with an accented stroke. Read each cycle left to right, wrapping its last number to its first.", ""]
    for section in sections:
        spec = MOVEMENTS[section["name"]]
        notes += [f"## {spec['title']}", "", f"{section['start_frame']/rate:.3f} s · {spec['material']} · {spec['text']}", "",
                  f"Successors around the cycle: {' → '.join(map(str,section['cycle'] + section['cycle'][:1]))}.", "",
                  "| Bell | Leader pitch | MIDI |", "|---:|---|---:|"]
        for bell, offset in enumerate(spec["scale"]):
            midi = spec["root"] + offset
            notes.append(f"| {bell} | {pitch_name(midi)} | {midi} |")
        weights = " · ".join(str(w) for w in spec["weights"])
        notes += ["", f"Successive strokes take {weights} pulses. After the last interval allow a further {spec['gap']:.3f} s before the next row.", "",
                  "| Row | Leader starts (s) | Pulse (s) | Order |", "|---:|---:|---:|---|"]
        for r, row in enumerate(section["rows"], 1):
            first = next(e for e in strikes if e["movement"]==section["name"] and e["row"]==r and e["position"]==1 and e["voice"]==1)
            pulse = spec["unit"]
            if section["name"] == "vesper":
                pulse *= 1 + .36 * (r-1) / (len(section["rows"])-1)
            notes.append(f"| {r} | {first['start_frame']/rate:.3f} | {pulse:.5f} | {' '.join(map(str,row))} |")
        notes += ["", " | ".join(f"Voice {i+1} at +{lag*spec['delay']:.4f} s, {trans:+} semitones" for i,(lag,trans,_,_) in enumerate(spec['voices'])), ""]
        coda = [e for e in strikes if e["movement"] == section["name"] and e["row"] == 0]
        if coda:
            notes += ["### Coda", "", "After the orbit, play these two independent closing strokes at the marked times. The regular canon delay ends with the final row.", "",
                      "| Voice | Frame | Time (s) | Sounding pitch | MIDI |", "|---:|---:|---:|---|---:|"]
            for e in coda:
                notes.append(f"| {e['voice']} | {e['start_frame']} | {e['start_frame']/rate:.5f} | {pitch_name(e['midi'])} | {e['midi']} |")
            notes.append("")
    notes += ["Every attack is in [strikes.csv](strikes.csv). Divide start_frame by the sample rate for exact time. Source links an answer to its leader. Row zero identifies the composed coda. Gain is the linear strike gain before mastering and pan runs from −1 (left) to +1 (right).", ""]
    (path/"score.md").write_text("\n".join(notes), encoding="utf8")
    meta = dict(format=1, seed=seed, movement=movement, rate=rate, frames=len(pcm), strikes=len(strikes),
                master_gain=gain, sections=sections,
                wav_sha256=hashlib.sha256((path/"sundial.wav").read_bytes()).hexdigest())
    if stem_files:
        meta["stem_files"] = stem_files
    (path/"edition.json").write_text(json.dumps(meta, indent=2)+"\n", encoding="utf8")
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1843)
    parser.add_argument("--movement", choices=["suite", *MOVEMENTS], default="suite")
    parser.add_argument("--rate", type=int, choices=[16000, 24000, 44100, 48000], default=RATE)
    parser.add_argument("--stems", action="store_true", help="also render aligned stereo WAVs for each voice at master gain")
    parser.add_argument("--out", type=Path, default=Path("edition"), help="new edition directory (default: edition)")
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output path already exists: {args.out}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        build = Path(tmp) / "edition"
        build.mkdir()
        result = write_edition(build, args.seed, args.movement, args.rate, args.stems)
        build.rename(args.out)
    print(f"{args.out}/sundial.wav · {result['frames']/args.rate:.3f} s · {result['strikes']} strikes · sha256 {result['wav_sha256']}")


if __name__ == "__main__":
    main()
