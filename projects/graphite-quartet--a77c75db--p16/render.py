"""Render the original four-player score. Run from any directory."""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import welch

from graphite import PENCILS, RATE, contact
from plate import make_plate

ROOT = Path(__file__).resolve().parent
NAMES = [pen.name for pen in PENCILS]


def load_score(directory):
    work = json.loads((directory / "work.json").read_text())
    with (directory / "strokes.tsv").open(newline="") as file:
        entries = list(csv.DictReader(file, delimiter="\t"))
    chapters = work["chapters"]
    groups = {c["id"]: [] for c in chapters}
    if len(groups) != len(chapters) or not groups:
        raise ValueError("chapter ids must be unique and nonempty")
    for row in entries:
        chapter = row["chapter"]
        start, duration = float(row["start_s"]), float(row["length_s"])
        if not np.isfinite([start, duration]).all() or start < 0 or duration <= 0.025:
            raise ValueError(f"invalid event time: {row}")
        knots = np.array(work["motifs"][row["motif"]], dtype=float)
        if knots.ndim != 2 or knots.shape[1] != 4 or len(knots) < 2:
            raise ValueError("motif needs [phase,x,y,pressure] knots")
        if knots[0,0] != 0 or knots[-1,0] != 1 or np.any(np.diff(knots[:,0]) <= 0):
            raise ValueError("motif phases must increase from 0 to 1")
        knots[:,1] = float(row["x_mm"]) + knots[:,1] * float(row["kx"])
        knots[:,2] = float(row["y_mm"]) + knots[:,2] * float(row["ky"])
        knots[:,3] *= float(row["force"])
        if not np.isfinite(knots).all() or np.any((knots[:,3] < 0) | (knots[:,3] > 1)):
            raise ValueError(f"invalid knot/pressure: {row}")
        groups[chapter].append({"voice": NAMES.index(row["voice"]), "start":start,
                               "dur":duration,"knots":knots,"motif":row["motif"]})
    for chapter in chapters:
        prev = [0.0] * 4
        if not np.isfinite(chapter["seconds"]) or round(chapter["seconds"] * RATE) < 1:
            raise ValueError("chapter duration must span at least one sample")
        for event in sorted(groups[chapter["id"]], key=lambda e: e["start"]):
            v = event["voice"]
            end = event["start"] + event["dur"]
            if event["start"] < prev[v] - 1e-7 or end > chapter["seconds"] + 1e-7:
                raise ValueError(f"overlap or out-of-chapter event: {chapter['id']} {event}")
            prev[v] = end
    return work, groups


def write_indexes(out, chapters):
    with (out / "chapters.tsv").open("w",newline="") as file:
        table = csv.writer(file, delimiter="\t", lineterminator="\n")
        table.writerow(("chapter","title","from_s","to_s","voices","strokes","full_ensemble_s","cue"))
        for c in chapters:
            table.writerow((c["id"],c["title"],c["start_s"],c["end_s"],
                            "/".join(c["voices"]),c["strokes"],c["all_active_s"],c["cue"]))
    cue = ['PERFORMER "Graphite Quartet"', 'TITLE "Fold a Blank Sheet"',
           'FILE "graphite-quartet.flac" WAVE']
    for i, c in enumerate(chapters,1):
        frame = round(75 * c["start_s"])
        index = f"{frame//4500:02d}:{frame%4500//75:02d}:{frame%75:02d}"
        cue.extend([f'  TRACK {i:02d} AUDIO', f'    TITLE "{c["title"]}"',
                    f'    INDEX 01 {index}'])
    (out / "chapters.cue").write_text("\n".join(cue) + "\n")


def dbfs(amplitude):
    return round(float(20 * np.log10(amplitude)), 2) if amplitude > 0 else None


def render(score, out, seed=None, wav=False):
    work, groups = load_score(score)
    seed = work["seed"] if seed is None else seed
    out.mkdir(parents=True, exist_ok=True)
    chapters, page = [], []
    cursor = 0
    for chapter in work["chapters"]:
        n = round(chapter["seconds"] * RATE)
        data = np.zeros((n,2))
        activity = np.zeros(n, dtype=int)
        events = groups[chapter["id"]]
        voices = sorted({e["voice"] for e in events})
        for event in events:
            voice = event["voice"]
            sound, touching = contact(event["knots"], event["dur"], PENCILS[voice], seed,
                                      with_contact_mask=True)
            begin = round(event["start"] * RATE)
            data[begin:begin + len(sound)] += sound
            activity[begin:begin + len(sound)] += touching
        overlap = np.count_nonzero(activity == len(voices)) if voices else 0
        c = dict(chapter, start_s=cursor / RATE, end_s=(cursor+n)/RATE,
                 voices=[NAMES[i] for i in voices], strokes=len(events),
                 all_active_s=round(overlap / RATE,4))
        page.append(data)
        chapters.append(c)
        cursor += n
    # One gain for the entire performance keeps the chapter dynamics intact.
    piece = np.concatenate(page)
    peak = float(np.max(np.abs(piece)))
    gain = .87 / peak if peak else 1.0
    pcm = np.rint(piece * gain * 32767).astype("<i2")
    flac = out / "graphite-quartet.flac"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","s16le",
                    "-ar",str(RATE),"-ac","2","-i","pipe:0","-c:a","flac",
                    "-compression_level","8","-metadata","title=" + work["title"],
                    "-metadata","album=" + work["subtitle"],str(flac)],input=pcm.tobytes(),check=True)
    if wav:
        wavfile.write(out / "graphite-quartet.wav", RATE, pcm)
    write_indexes(out, chapters)
    make_plate(work, groups, out / "action-score.svg")
    for c in chapters:
        block = pcm[round(c["start_s"] * RATE):round(c["end_s"] * RATE)] / 32768.
        rms = np.sqrt(np.mean(block**2,axis=0))
        f,p = welch(block.mean(axis=1), fs=RATE, nperseg=min(1024, len(block)))
        total_power = p.sum()
        c["rms_dbfs_lr"] = [dbfs(level) for level in rms]
        c["peak_dbfs"] = dbfs(np.abs(block).max())
        c["centroid_hz"] = round(float(f @ p / total_power),2) if total_power else None
        high_power = p[(f>=3000)&(f<12000)].sum()
        c["energy_3k_12k_percent"] = round(float(100*high_power/total_power),4) if total_power else None
    report = {"title":work["title"],"seed":seed,"sample_rate":RATE,"channels":2,
              "samples_per_channel":len(pcm),"duration_s":len(pcm)/RATE,
              "master_gain":round(float(gain),7),
              "pcm_s16le_sha256":hashlib.sha256(pcm.tobytes()).hexdigest(),
              "peak_pcm":int(np.abs(pcm).max()),"chapters":chapters}
    (out / "master.json").write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False) + "\n")
    print(f"{work['title']} / {len(pcm)/RATE:.2f} s / {sum(c['strokes'] for c in chapters)} strokes / {flac.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score",type=Path,default=ROOT / "score")
    parser.add_argument("--out",type=Path,default=ROOT / "media")
    parser.add_argument("--seed",type=int)
    parser.add_argument("--wav",action="store_true",help="also write the full 16-bit lossless WAV")
    args = parser.parse_args()
    render(args.score,args.out,args.seed,args.wav)
