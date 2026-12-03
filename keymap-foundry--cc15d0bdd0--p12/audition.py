"""Render a sparse, editable polyphonic score using only pitches in the SysEx stream."""
from array import array
import csv
import math
import sys
import wave
from mts_read import read_stream

RATE = 32000


def render(args):
    if not math.isfinite(args.bpm) or args.bpm <= 0:
        raise ValueError("tempo must be positive and finite")
    pitches = {}
    address = None
    for note in read_stream(args.syx.read_bytes()):
        selection = note["device"], note["program"]
        if address is not None and selection != address:
            raise ValueError("audition expects a single device and program")
        address = selection
        if note["status"] == "tuned":
            pitches[note["key"]] = note["decoded_hz"]
    voices = []
    silent = 0
    end = 0
    with args.score.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        fields = ("beat","key","beats","gain")
        if sorted(reader.fieldnames or []) != sorted(fields):
            raise ValueError("score header must contain beat,key,beats,gain exactly once")
        for row in reader:
            line = reader.line_num
            if None in row or any(row[field] in (None, "") for field in fields):
                raise ValueError(f"score line {line}: expected four populated columns")
            try:
                beat, length, gain = (float(row[k]) for k in ("beat","beats","gain"))
                key = int(row["key"])
            except ValueError as err:
                raise ValueError(f"score line {line}: invalid number ({err})") from err
            if not (0 <= beat and 0 < length and 0 <= key <= 127 and 0 <= gain <= 1
                    and all(map(math.isfinite, (beat, length, gain)))):
                raise ValueError(f"score line {line}: invalid beat, key, duration or gain")
            start = round(beat * 60 / args.bpm * RATE)
            hold = round(length * 60 / args.bpm * RATE)
            end = max(end, start+hold)
            if key in pitches and gain > 0:
                voices.append((start, hold, pitches[key], gain))
            else:
                silent += 1
    if not voices:
        raise ValueError("score has no events with a tuned key and positive gain")
    if end > RATE*600:
        raise ValueError("audition renders at most ten minutes per score")
    tail = round(RATE * .28)
    mix = array("d", [0]) * (end+tail)
    for start, hold, hz, gain in voices:
        partials = [(h,amp) for h,amp in ((1,1), (2,.25), (4,.09)) if hz*h < RATE/2]
        omega = 2*math.pi*hz/RATE
        for i in range(hold+tail):
            t = i/RATE
            release = max(0, i-hold)/tail
            env = min(1, t/.012) * math.exp(-1.85*t) * (1-release)**3
            mix[start+i] += gain*env*sum(amp*math.sin(h*omega*i) for h,amp in partials)
    peak = max(abs(s) for s in mix)
    samples = array("h", (round(s/max(peak, 0.01)*26500) for s in mix))
    if sys.byteorder != "little":
        samples.byteswap()
    with wave.open(str(args.wav),"wb") as out:
        out.setparams((1,2,RATE,0,"NONE","not compressed"))
        out.writeframes(samples.tobytes())
    print(f"{len(voices)} sounding events, {silent} omitted, {len(mix)/RATE:.3f} s -> {args.wav}")
