"""Replay the three pinned MakeMusic files supplied by the caller, entirely offline.

The oracle uses the known bar lengths of these editions and separate XML passes for
each instrument. It does not import the exporter. Only statistical results are printed.
"""
import csv
import hashlib
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from read_midi import read_midi

# Fingerprint, quarter-note tempo, length of first/next bars, bar count.
SCORES = {
    "BrahWiMeSample.musicxml": ("515c23413d01554f96d66ee3f7d491bbd1d8a1d091c4281a18f04fb7845ba61a", 96, F(4), 4, 13),
    "Dichterliebe01.musicxml": ("602068e968e796d343e03eaf9de083af455dcdd6668837fc54f85457e47c1224", 38, F(1,4), 2, 27),
    "FaurReveSample.musicxml": ("05d20b22e88a951eb197be74fd0fb4f729b77fedc72a372c4a2b7ed69d7cd12e", 60, F(3), 3, 15)
}


def references(root, starts):
    expected = defaultdict(Counter)
    for part in root.findall("part"):
        divisions = None
        for start, measure in zip(starts, part.findall("measure"), strict=True):
            current = start
            for node in measure:
                if node.find("divisions") is not None:
                    divisions = F(node.findtext("divisions"))
                if node.find("duration") is None:
                    continue
                duration = F(node.findtext("duration")) / divisions
                if node.tag == "backup":
                    current -= duration
                elif node.tag == "forward":
                    current += duration
                elif node.tag == "note":
                    if node.find("chord") is None:
                        onset = current
                        current += duration
                    if node.find("pitch") is not None:
                        lane = (part.attrib["id"], node.findtext("staff","1"),node.findtext("voice","1"))
                        key = {"C":0, "D":2, "E":4, "F":5, "G":7, "A":9, "B":11}[node.findtext("pitch/step")]
                        pitch = key + int(node.findtext("pitch/alter","0")) + 12*(int(node.findtext("pitch/octave"))+1)
                        types = {tie.attrib["type"] for tie in node.findall("tie")}
                        if "stop" not in types:
                            expected[lane][(onset,"on",pitch)] += 1
                        if "start" not in types:
                            expected[lane][(onset+duration,"off",pitch)] += 1
    return expected


def check(path, dest, specification):
    signature, tempo, first, subsequent, count = specification
    assert hashlib.sha256(path.read_bytes()).hexdigest() == signature, f"Edition mismatch: {path.name}"
    score = ET.parse(path)
    starts = [F(0)] + [first + i*subsequent for i in range(count-1)]
    finish = first + (count-1)*subsequent
    expected = references(score, starts)
    subprocess.run([sys.executable, "-B", ROOT/"choir.py","export",path,dest],
                   check=True, stdout=subprocess.DEVNULL)
    with (dest/"timeline.csv").open() as file:
        rows = list(csv.DictReader(file))
    labels = [b.attrib["number"] for b in score.findall("part")[0].findall("measure")]
    assert [r["measure"] for r in rows] == labels
    micros = round(F(60000000,tempo))
    for row, start in zip(rows, starts, strict=True):
        assert F(row["start_quarters"]) == start
        assert abs(F(row["start_seconds"])*1000000 - start*micros) <= F(1,2)
    with (dest/"lanes.csv").open() as file:
        lanes = list(csv.DictReader(file))
    seen = set()
    for row in lanes:
        lane = tuple(row[field] for field in ("part","staff","voice"))
        assert lane not in seen
        seen.add(lane)
        ppq, events = read_midi(dest/row["file"])
        assert events[-1] == (finish*ppq,"end",0)
        assert [e for e in events if e[1]=="tempo"] == [(0,"tempo",micros)]
        actual = Counter((F(tick,ppq),kind,pitch) for tick,kind,pitch in events if kind in ("on","off"))
        assert actual == expected[lane], (path.name, lane, actual-expected[lane], expected[lane]-actual)
        attacks = sum(n for (_, kind, _), n in actual.items() if kind=="on")
        assert int(row["attacks"]) == attacks
        print(f"  {'/'.join(lane):10} attacks={attacks:3} events={actual.total():3} end={finish*ppq} tick")
    assert seen == expected.keys() and len(seen) == len(lanes)
    print(f"  PASS {len(rows)} bar starts and seconds; {len(lanes)} lane event multisets; {finish} quarters")


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    with TemporaryDirectory() as workspace:
        for name, spec in SCORES.items():
            print(name, spec[0], flush=True)
            check(directory/name, Path(workspace)/Path(name).stem, spec)
