"""Build a chaptered intervention edit from the same performance windows."""
import csv
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile

FS = 48000
GAIN = .56
GAP = round(.32 * FS)
CASES = ("水线显影", "倒流", "底栖")
VERSIONS = (
    ("linear", "线性相加"),
    ("product", "双边带"),
    ("low", "滤出低音"),
    ("mute", "合奏关低音"),
    ("concert", "原合奏"),
)

def make_edition(stems, dest, evidence):
    with (evidence/"notes.csv").open() as f:
        notes = list(csv.DictReader(f))
    waves = {}
    for name in ("x","y","product","difference","master"):
        sr, data = wavfile.read(stems/(name+".wav"))
        if sr != FS:
            raise ValueError("Unexpected sample rate")
        waves[name] = data.astype(float)/32767
    sequence, cues = [], []
    clock = 0
    for phrase in CASES:
        events = [n for n in notes if n["phrase"]==phrase]
        start = int(events[0]["start_sample"])
        end = int(events[-1]["end_sample"])
        selection = slice(start,end)
        diff = waves["difference"][selection]
        # The selected pages have three distinct low-bus performances: a written
        # two-note entrance, a 1.25 send and a 1.26 send. Preserve sample automation.
        low_send = np.empty(end-start)
        for i,n in enumerate(events):
            a,b = int(n["start_sample"])-start, int(n["end_sample"])-start
            if phrase==CASES[0]:
                low_send[a:b]=np.minimum(1.,(i+np.arange(b-a)/(b-a))/2)
            else:
                low_send[a:b]=1.25 if phrase==CASES[1] else 1.26
        concert = waves["master"][selection]
        versions = (waves["x"][selection]+waves["y"][selection],waves["product"][selection],
                    diff,concert-(.85*low_send*diff)[:,None],concert)
        # Identical equal-power edge tapers and gain for every cut; do not
        # independently normalize the interventions or refill the last near-silence.
        taper = np.ones(end-start)
        edge = np.sin(np.linspace(0,np.pi/2,round(.016*FS)))**2
        taper[:len(edge)],taper[-len(edge):] = edge,edge[::-1]
        for (key,label),v in zip(VERSIONS,versions,strict=True):
            if v.ndim==1:
                v = np.column_stack((v,v))
            clip = GAIN*taper[:,None]*v
            if np.max(abs(clip))>=1:
                raise ValueError("Edit clips at author gain")
            stop = clock+len(clip)
            title = f"{events[0]['movement']} · {phrase} · {label}"
            cues.append(dict(title=title,phrase=phrase,kind=key,source_start=start,
                             source_end=end,edit_start=clock,edit_end=stop))
            sequence.extend([clip,np.zeros((GAP,2))])
            clock = stop+GAP
    sequence.pop()
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        mixed = Path(tmp)/"study.wav"
        meta = Path(tmp)/"study.txt"
        wavfile.write(mixed,FS,np.round(32767*np.concatenate(sequence)).astype(np.int16))
        lines = [";FFMETADATA1","title=第三部在水下 · 同句五听","artist=Submerged Third"]
        for cue in cues:
            lines += ["[CHAPTER]",f"TIMEBASE=1/{FS}",f"START={cue['edit_start']}",
                      f"END={cue['edit_end']}",f"title={cue['title']}"]
        meta.write_text("\n".join(lines)+"\n")
        subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(mixed),
                        "-f","ffmetadata","-i",str(meta),"-map","0:a:0","-map_metadata","1",
                        "-map_chapters","1","-c:a","alac","-movflags","+faststart",
                        str(Path(tmp)/"five-listenings.m4a")],check=True)
        (Path(tmp)/"five-listenings.m4a").replace(dest/"five-listenings.m4a")
    (evidence/"edit-cues.json").write_text(json.dumps(
        {"sample_rate":FS,"common_gain":GAIN,"edge_fade_seconds":.016,
         "between_cues_seconds":GAP/FS,"cues":cues},ensure_ascii=False,indent=2)+"\n")
