"""Compare an actual JDK MIDI decode to every field represented in the SMF."""
import json
import subprocess
import sys
import tempfile
import zipfile
from fractions import Fraction
from pathlib import Path


def check(bundle):
    with zipfile.ZipFile(bundle) as z, tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp, "score.mid")
        p.write_bytes(z.read("score.mid"))
        m = json.loads(z.read("events.json"))
        proc = subprocess.run(["java", str(Path(__file__).with_name("Decode.java")), str(p)],
                              capture_output=True, text=True, check=True)
    lines = proc.stdout.splitlines()
    assert lines.pop(0) == f"H\t1\t{m['ppq']}\t{len(m['voices']) + 1}"
    decoded = [line.split("\t") for line in lines]
    expected = []
    def event(track, tick, *fields):
        expected.append([str(s) for s in (track, tick, *fields)])
    event(0, 0, "x", 3, m["title"].encode().hex())
    event(0, 0, "x", 81, round(Fraction(60_000_000, m["tempo"])).to_bytes(3, "big").hex())
    a,b = map(int,m["meter"].split("/"))
    event(0, 0, "x", 88, bytes([a,b.bit_length()-1,24,8]).hex())
    event(0, m["end"], "x", 47, "")
    count = 0
    for i,v in enumerate(m["voices"], 1):
        ch = v["channel"]
        event(i, 0, "x", 3, v["name"].encode().hex())
        event(i, 0, "m", 192+ch, v["program"], 0)
        for n in v["notes"]:
            event(i,n["on"],"m",144+ch,n["pitch"],n["velocity"])
            event(i,n["off"],"m",128+ch,n["pitch"],0)
            count += 1
        event(i,m["end"],"x",47,"")
    assert decoded == expected, "decoded MIDI differs from manifest"
    print(f"OpenJDK independent SMF decode: {len(m['voices'])+1} tracks, {count} paired notes, "
          f"{len(expected)} events matched including metadata and exact tick order.")


if __name__ == "__main__":
    check(sys.argv[1])
