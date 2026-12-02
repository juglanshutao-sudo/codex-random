"""Cold-render and compare the distributed master and all published listening aids."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
from xml.etree import ElementTree

import numpy as np

ROOT = Path(__file__).resolve().parent


def run(script, *args):
    subprocess.run([sys.executable,str(ROOT / script),*map(str,args)],check=True)


def decode(path):
    return subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-c:a","pcm_s16le",
                                   "-f","s16le","pipe:1"])


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    media = ROOT / "media"
    notes = ROOT / "evidence"
    master = json.loads((media / "master.json").read_text())
    packaged = decode(media / "graphite-quartet.flac")
    expected = master["pcm_s16le_sha256"]
    assert digest(packaged) == expected
    pcm = np.frombuffer(packaged, dtype="<i2").reshape(-1,2)
    assert len(pcm) == 1920000 and np.max(np.abs(pcm)) == 28507
    assert np.any(pcm[:,0] != pcm[:,1])
    boundaries = [0,12,25,40,60]
    with (ROOT/"score"/"strokes.tsv").open(newline="") as f:
        events = list(csv.DictReader(f,delimiter="\t"))
    with (media/"chapters.tsv").open(newline="") as f:
        chapters = list(csv.DictReader(f,delimiter="\t"))
    assert len(chapters) == 4 and len(events) == 72
    assert "INDEX 01 00:40:00" in (media/"chapters.cue").read_text()
    coverage = np.zeros(len(pcm),dtype=np.uint8)
    for i, c in enumerate(chapters):
        assert float(c["from_s"]) == boundaries[i] and float(c["to_s"]) == boundaries[i+1]
        group = [e for e in events if e["chapter"] == c["chapter"]]
        assert len({e["voice"] for e in group}) == i+1
        for e in group:
            a = round((boundaries[i] + float(e["start_s"]))*32000)
            b = a + round(float(e["length_s"])*32000)
            coverage[a:b] += 1
        segment = coverage[boundaries[i]*32000:boundaries[i+1]*32000]
        assert segment.max() == i+1
        assert abs((segment == i+1).sum()/32000-float(c["full_ensemble_s"])) < .0001
    assert np.max(np.abs(pcm[coverage==0])) == 0
    root = ElementTree.parse(media/"action-score.svg").getroot()
    assert len(root.findall("{http://www.w3.org/2000/svg}polyline")) == len(events)
    with tempfile.TemporaryDirectory(prefix=".verify-",dir=ROOT) as temp:
        out=Path(temp)
        run("render.py","--out",out,"--wav")
        with wave.open(str(out/"graphite-quartet.wav"),"rb") as f:
            assert (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes()) == (2,2,32000,1920000)
            assert f.readframes(f.getnframes()) == packaged
        assert decode(out/"graphite-quartet.flac") == packaged
        for name in ("master.json","chapters.tsv","chapters.cue","action-score.svg"):
            assert (out/name).read_bytes() == (media/name).read_bytes(),name
        run("checks.py","--out",out)
        assert (out/"controls.json").read_bytes() == (notes/"controls.json").read_bytes()
        assert (out/"control-strip.wav").read_bytes() == (notes/"control-strip.wav").read_bytes()
        run("audition.py","--media",out,"--out",out)
        assert decode(out/"ear-map.flac") == decode(notes/"ear-map.flac")
        assert (out/"ear-map.json").read_bytes() == (notes/"ear-map.json").read_bytes()
    print(f"PASS: lossless PCM {expected}\n"
          f"PASS: 72 contacts, 4 movements, {np.sum(coverage==0)/32000:.2f} s true silence; "
          "matching WAV, FLAC, diagrams, indexes and listening aids")

if __name__ == "__main__":
    main()
