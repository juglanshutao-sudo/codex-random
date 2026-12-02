"""Compile a small Foley score to a stereo master and a sample-accurate cue sheet."""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import random
import re
import shutil
import struct
import sys
import tempfile
import wave

RATE = 24000
VOICES = {"rain", "foot", "hinge", "bell", "latch", "paper", "whistle"}
IDENT = re.compile(r"[a-z][a-z0-9_-]{0,47}\Z")


class ScoreError(ValueError):
    pass


def number(value, lo, hi, name, integer=False):
    if type(value) not in ((int,) if integer else (int, float)) or not lo <= value <= hi:
        raise ScoreError(f"{name} must be in [{lo}, {hi}]")
    return value


def plan(score):
    if not isinstance(score, dict) or set(score) != {"title", "seed", "cues"}:
        raise ScoreError("score needs title, seed, cues")
    if not isinstance(score["title"], str) or not score["title"].strip():
        raise ScoreError("title must be a nonempty string")
    number(score["seed"], 0, 2**32-1, "seed", True)
    rows = score["cues"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 256:
        raise ScoreError("expected 1 to 256 cues")
    cues = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ScoreError("each cue must be an object")
        cid = row.get("id")
        if not isinstance(cid, str) or not IDENT.fullmatch(cid) or cid in cues:
            raise ScoreError(f"invalid or repeated cue id: {cid!r}")
        allowed = {"id","voice","ms","gain","pan","pan_end","at","from","offset"}
        if set(row)-allowed or not isinstance(row.get("voice"), str) or row["voice"] not in VOICES:
            raise ScoreError(f"{cid}: unknown field or voice")
        if ("at" in row) == ("from" in row) or ("at" in row and "offset" in row):
            raise ScoreError(f"{cid}: choose at, or from with optional offset")
        number(row.get("ms"), 10, 60000, cid+".ms", True)
        number(row.get("gain", .7), 0, 2, cid+".gain")
        for key in ("pan", "pan_end"):
            number(row.get(key, 0), -1, 1, cid+"."+key)
        if "at" in row:
            number(row["at"], 0, 60000, cid+".at", True)
        else:
            ref = row["from"]
            if not isinstance(ref, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}\.(start|end)", ref):
                raise ScoreError(f"{cid}: from must be cue.start or cue.end")
            number(row.get("offset", 0), -60000, 60000, cid+".offset", True)
        cues[cid] = row
    starts = {}
    def start(cid, path):
        if cid in starts:
            return starts[cid]
        if cid in path:
            raise ScoreError("dependency cycle: " + " -> ".join([*path, cid]))
        if cid not in cues:
            raise ScoreError(f"{path[-1]}: unknown cue {cid}")
        cue = cues[cid]
        if "at" in cue:
            t = cue["at"]
        else:
            parent, edge = cue["from"].split(".")
            t = start(parent, [*path,cid]) + cue.get("offset", 0)
            if edge == "end":
                t += cues[parent]["ms"]
        if t < 0 or t + cue["ms"] > 60000:
            raise ScoreError(f"{cid}: timeline outside 0..60000 ms")
        starts[cid] = t
        return t
    for cid in cues:
        start(cid, [])
    if sum(c["ms"] for c in rows) > 240000:
        raise ScoreError("score exceeds four minutes of combined voices")
    return [dict(cues[cid],start_frame=starts[cid]*24,end_frame=(starts[cid]+cues[cid]["ms"])*24)
            for cid in sorted(cues, key=lambda k:(starts[k],k))]


def voice(kind, frames, rng):
    low = phase = 0.
    bell = rng.uniform(410,530)
    for i in range(frames):
        t = i/RATE
        u = i/(frames-1)
        noise = rng.uniform(-1,1)
        low += .09*(noise-low)
        if kind == "rain":
            sample = .8*low + .18*noise*(.6+.4*math.sin(t*2.8)) + (.8*noise if rng.random()<.002 else 0)
        elif kind == "foot":
            sample = math.exp(-13*t)*(.7*math.sin(math.tau*(57*t+.8*(1-math.exp(-25*t)))) + 1.1*low)
            sample += .22*noise*math.exp(-34*abs(t-.08))
        elif kind == "hinge":
            phase += math.tau*(290+160*u+34*math.sin(t*17))/RATE
            sample = (.56*math.sin(phase)+.17*math.sin(3*phase))*(.15+.85*math.sin(12*t)**2)
        elif kind == "bell":
            sample = sum(a*math.exp(-d*t)*math.sin(math.tau*bell*f*t) for f,a,d in [(1,.6,2),(2.68,.24,3.7),(4.3,.13,5)])
        elif kind == "latch":
            sample = (noise*.55 + math.sin(1970*t)*.65)*max(math.exp(-75*t),.75*math.exp(-100*abs(t-.075)))
        elif kind == "paper":
            sample = (noise-low)*(.12+.58*math.sin(t*20)**8)*(.5+.5*math.sin(math.pi*u))
        else:
            phase += math.tau*(740+46*math.sin(math.pi*u)+5*math.sin(32*t))/RATE
            sample = .59*math.sin(phase)+.1*math.sin(phase*2)+.35*low
        # A short fade avoids a discontinuity at edited cue boundaries.
        yield sample * min(1., i/(RATE*.003), (frames-1-i)/(RATE*.018))


def stereo_samples(seed, cue):
    n = cue["end_frame"] - cue["start_frame"]
    key = f"{seed}/{cue['id']}".encode()
    rng = random.Random(int.from_bytes(hashlib.sha256(key).digest(), "big"))
    left = cue.get("pan", 0)
    right = cue.get("pan_end", left)
    for i, sample in enumerate(voice(cue["voice"], n, rng)):
        theta = (left + (right-left)*i/(n-1) + 1)*math.pi/4
        amp = sample * cue.get("gain", .7)
        yield amp*math.cos(theta), amp*math.sin(theta)


def render(score):
    cues = plan(score)
    frames = max(c["end_frame"] for c in cues)
    mix = array('d', [0.]) * (frames*2)
    for cue in cues:
        peak = 0.
        peak_at = cue["start_frame"]
        for frame, (left, right) in enumerate(stereo_samples(score["seed"], cue), cue["start_frame"]):
            mix[frame*2] += left
            mix[frame*2+1] += right
            absolute = max(abs(left), abs(right))
            if absolute > peak:
                peak, peak_at = absolute, frame
        cue["pre_bus_peak"] = peak
        cue["peak_frame"] = peak_at
    peak = max(map(abs,mix))
    gain = min(1., .94/peak) if peak else 1.
    pcm = array('h',(round(sample*gain*32767) for sample in mix))
    if sys.byteorder != 'little':
        pcm.byteswap()
    return pcm.tobytes(),dict(title=score["title"],sample_rate=RATE,frames=frames,pre_gain_peak=peak,
                              master_gain=gain,peak_dbfs=round(20*math.log10(peak*gain),3) if peak else None,cues=cues)


def write_stem(path, seed, cue, frames, gain):
    # WAVE_FORMAT_IEEE_FLOAT retains headroom even when other voices cancel a peak.
    payload = array('f', [0.]) * (frames*2)
    for frame, (left, right) in enumerate(stereo_samples(seed, cue), cue["start_frame"]):
        payload[2*frame] = left*gain
        payload[2*frame+1] = right*gain
    if sys.byteorder != 'little':
        payload.byteswap()
    with path.open("wb") as f:
        size = len(payload)*4
        f.write(struct.pack("<4sI4s", b"RIFF", size+48, b"WAVE"))
        f.write(struct.pack("<4sIHHIIHH", b"fmt ", 16, 3, 2, RATE, RATE*8, 8, 32))
        f.write(struct.pack("<4sII", b"fact", 4, frames))
        f.write(struct.pack("<4sI", b"data", size))
        payload.tofile(f)


def compile_score(source, target, stems=(), all_stems=False):
    if target.exists():
        raise ScoreError("output directory already exists")
    data = source.read_bytes()
    score = json.loads(data)
    pcm, sheet = render(score)
    known = {cue["id"] for cue in sheet["cues"]}
    selected = known if all_stems else set(stems)
    if set(stems)-known:
        raise ScoreError("unknown stem IDs: " + ", ".join(sorted(set(stems)-known)))
    folder = Path(tempfile.mkdtemp(prefix=".foley-",dir=target.parent))
    try:
        with wave.open(str(folder/"master.wav"),"wb") as w:
            w.setparams((2,2,RATE,0,"NONE",""))
            w.writeframes(pcm)
        if selected:
            (folder/"stems").mkdir()
            for cue in sheet["cues"]:
                if cue["id"] in selected:
                    cue["stem"] = f"stems/{cue['id']}.wav"
                    write_stem(folder/cue["stem"], score["seed"], cue, sheet["frames"], sheet["master_gain"])
        sheet["pcm_sha256"] = hashlib.sha256(pcm).hexdigest()
        (folder/"timeline.json").write_text(json.dumps(sheet,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (folder/"score.json").write_bytes(data)
        folder.rename(target)
    finally:
        if folder.exists():
            shutil.rmtree(folder)
    return sheet


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("output", type=Path,help="new directory under an existing parent")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--stem", action="append", default=[], help="export this cue at its score position; repeatable")
    group.add_argument("--all-stems", action="store_true", help="export every cue on the master clock and gain")
    args = parser.parse_args()
    try:
        summary = compile_score(args.score,args.output,args.stem,args.all_stems)
    except (OSError, ValueError) as exc:
        parser.exit(2,f"foley: {exc}\n")
    print(f"{summary['title']} · {len(summary['cues'])} cues · {summary['frames']} stereo frames")
