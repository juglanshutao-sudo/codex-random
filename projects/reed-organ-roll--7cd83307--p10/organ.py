"""Breath Register — render a text score, or cut a cue from a rendered performance."""
import argparse
import csv
import hashlib
import json
import shutil
import sys
import tempfile
import wave
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np
from engine import simulate, synthesize
from score import RATE, RANKS, load, pitch_name


def wav(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(samples)


def registration(score, grid, pressure, dry):
    """Print the original line of the music plus a pressure trace and stroke spans."""
    left, width, line = 90, 735, 168
    bars = int(np.ceil(score.beats/8))
    pitches = [p for _, _, p in score.notes]
    low, high = (min(pitches), max(pitches)) if pitches else (48, 72)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{141+line*bars}" role="img">',
           f'<title>{escape(score.title)} — registration roll</title>',
           '<style>text{font-family:serif;fill:#201d1c}.small{font:11px monospace}.label{font:13px sans-serif}</style>',
           '<rect width="100%" height="100%" fill="#fff9ec"/>',
           f'<text x="38" y="43" font-size="32">{escape(score.title)}</text>',
           f'<text x="40" y="70" class="label">BREATH REGISTER   /   {score.tempo:g} BPM   /   pitch rises ↑   ·   copper = pumping   ·   red = unpowered under load</text>',
           f'<text x="40" y="87" class="small">F foundation   /   C clarion   /   8 octave   ·   {score.wind} wind</text>']
    stops = score.stops + [(score.frames, ())]
    for k in range(bars):
        first, last = k*8, min(k*8+8, score.beats)
        a, b = score.frame(first), score.frame(last)
        y = 129 + k*line
        scale = width / (score.frame(first+8)-a)
        def x(t):
            return left + (t-a)*scale
        def segment(start, end, yy, color, thickness):
            if start < b and end > a:
                out.append(f'<path d="M{x(max(a,start)):.2f} {yy:.2f}H{x(min(b,end)):.2f}" stroke="{color}" stroke-width="{thickness}"/>')
        for i in range(9):
            t = score.frame(first+i)
            if t > b:
                break
            out.append(f'<path d="M{x(t):.2f} {y}v106" stroke="#d2c8b6"/><text x="{x(t):.2f}" y="{y-5}" class="small">{first+i:g}</text>')
        for yy, label in ((y+13, "stops"), (y+53, "keys"), (y+88, "wind"), (y+109, "stroke")):
            out.append(f'<text x="34" y="{yy}" class="small">{label}</text>')
        for (s, ranks), (e, _) in zip(stops, stops[1:]):
            if e > a and s < b:
                label = "/".join({"foundation":"F","clarion":"C","octave":"8"}[r] for r in ranks) or "off"
                out.append(f'<text x="{x(max(s,a))+3:.2f}" y="{y+13}" class="small">{label}</text>')
        for start, end, p in score.notes:
            segment(start, end, y+64-(p-low)/max(1,high-low)*38, "#29474b", 3.5)
        trace = [(x(a),y+95-23*np.interp(a,grid,pressure))]
        inside = np.flatnonzero((grid>a)&(grid<b))
        for idx in inside[::max(1,len(inside)//400)]:
            trace.append((x(grid[idx]),y+95-23*pressure[idx]))
        trace.append((x(b),y+95-23*np.interp(b,grid,pressure)))
        out.append('<polyline points="'+' '.join(f'{xx:.2f},{yy:.2f}' for xx,yy in trace)+'" fill="none" stroke="#29474b" stroke-width="1.5"/>')
        for s,e,_ in score.pumps:
            segment(s,e,y+106,"#aa6027",5)
        for s,e in dry:
            segment(s,e,y+96,"#a13631",2.5)
        cues = [f"{round(t/RATE*score.tempo/60, 3):g}  {name}" for t,name in score.cues if a<=t<b]
        out.append(f'<text x="{left}" y="{y+133}" class="small">{escape("   /   ".join(cues))}</text>')
    return "\n".join(out+["</svg>"])


def render(source, dest):
    if dest.exists():
        raise ValueError(f"destination already exists: {dest}")
    score = load(source)
    grid, pressure, ledger, dry = simulate(score)
    pcm = synthesize(score, grid, pressure)
    cues = {name: [start, end] for (start,name),(end,_) in zip(score.cues, score.cues[1:]+[(score.frames,None)])}
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".breath-", dir=dest.parent))
    try:
        wav(tmp/"performance.wav", pcm.tobytes())
        with (tmp/"air.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow("start_frame end_frame cue keys stops pumped requested spent spilled reserve_in reserve_out pressure_out".split())
            for row in ledger:
                writer.writerow(list(row[:5])+[f"{v:.9f}" for v in row[5:]])
        (tmp/"registration.svg").write_text(registration(score,grid,pressure,dry), encoding="utf-8")
        summary = {"wind":score.wind, "title":score.title, "score_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
                   "rate_hz":RATE, "frames":len(pcm), "pcm_sha256":hashlib.sha256(pcm.tobytes()).hexdigest(),
                   "peak_dbfs":round(20*np.log10(np.max(np.abs(pcm.astype(float)))/32768),3) if np.any(pcm) else None,
                   "cue_frames":cues, "unpowered_under_load_frames":dry,
                   "empty_under_load_frames":dry if score.wind=="reservoir" else [],
                   "final_reserve":round(ledger[-1][-2],9),
                   "total_pumped":round(sum(r[5] for r in ledger),9),
                   "total_spent":round(sum(r[7] for r in ledger),9),
                   "total_spilled":round(sum(r[8] for r in ledger),9),
                   "stops":[{"frame":t,"beat":round(t/RATE*score.tempo/60,3),"ranks":r} for t,r in score.stops]}
        (tmp/"performance.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n", encoding="utf-8")
        tmp.rename(dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{score.title} | {len(pcm)/RATE:.3f} s | {len(dry)} unpowered spans | {dest}")


def clip(folder, name, target):
    manifest = json.loads((folder/"performance.json").read_text(encoding="utf-8"))
    if name not in manifest["cue_frames"]:
        raise ValueError("available cues: " + ", ".join(manifest["cue_frames"]))
    a,b = manifest["cue_frames"][name]
    with wave.open(str(folder/"performance.wav"),"rb") as w:
        if w.getparams()[:4] != (1,2,RATE,manifest["frames"]) or not 0 <= a < b <= w.getnframes():
            raise ValueError("manifest and WAV format or duration disagree")
        # Verify and slice the same in-memory snapshot, including samples outside the cue.
        pcm = w.readframes(w.getnframes())
        if len(pcm) != 2 * manifest["frames"]:
            raise ValueError("performance has truncated samples")
        if hashlib.sha256(pcm).hexdigest() != manifest.get("pcm_sha256"):
            raise ValueError("PCM checksum disagrees with the manifest; render the score to a fresh directory")
        raw = pcm[2*a:2*b]
    with target.open("xb") as output:
        with wave.open(output,"wb") as w:
            w.setparams((1,2,RATE,b-a,"NONE","not compressed"))
            w.writeframes(raw)
    print(f"{name} | frames [{a}, {b}) | {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    p=subs.add_parser("render", help="compile a .breath score into a new output directory")
    p.add_argument("score", type=Path)
    p.add_argument("out", type=Path)
    p=subs.add_parser("clip", help="copy exact cue frames from an existing render")
    p.add_argument("render", type=Path)
    p.add_argument("cue")
    p.add_argument("out", type=Path)
    args=parser.parse_args()
    try:
        if args.command=="render":
            render(args.score,args.out)
        else:
            clip(args.render,args.cue,args.out)
    except (ValueError, OSError, wave.Error, KeyError) as exc:
        parser.exit(2,f"breath: {exc}\n")


if __name__=="__main__":
    main()
