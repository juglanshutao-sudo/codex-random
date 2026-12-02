"""Independent CLI/PCM/MIDI check. Call with an extracted phase-score project path."""
import csv
from pathlib import Path
import subprocess
import sys
import json
import math
import wave
import tempfile
from array import array

project = Path(sys.argv[1]).resolve()
phase = str(project/"phase.py")


def cli(*a, good=True):
    r = subprocess.run([sys.executable,"-B",phase,*map(str,a)],capture_output=True,text=True)
    assert (r.returncode == 0) == good, (r.returncode,r.stdout,r.stderr)
    return r.stdout if good else r.stderr


def check_bundle(path):
    with (path/"events.csv").open() as f:
        ledger = list(csv.reader(f))[1:]
    decoded = subprocess.run(["java",str(project/"checks/MidiRead.java"),str(path/"score.mid")],capture_output=True,text=True,check=True).stdout.splitlines()
    assert sorted(tuple(x) for x in ledger) == sorted(tuple(x.split("\t")) for x in decoded[2:])
    with wave.open(str(path/"audition.wav")) as w:
        assert (w.getnchannels(), w.getsampwidth(),w.getframerate()) == (2,2,32000)
        samples=array("h");samples.frombytes(w.readframes(w.getnframes()))
        if sys.byteorder!="little": samples.byteswap()
        db=lambda v:round(10*math.log10(sum(x*x for x in v)/len(v)/32768**2),3)
        print("JDK",decoded[:2],"CSV/JDK notes",len(ledger),"PCM frames",w.getnframes(),"RMS dBFS L,R",db(samples[::2]),db(samples[1::2]),"peak",max(abs(x) for x in samples))
        assert max(abs(x) for x in samples) > 300
    return ledger


with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    demo = project/"examples/slipway.json"
    show=cli("show",demo,"--start",1,"--count",11)
    print("offset beat groups:",next(x for x in show.splitlines() if x.startswith("Keel")))
    print(cli("render",demo,tmp/"demo"))
    check_bundle(tmp/"demo")
    score=json.loads(demo.read_text())
    v=score["voices"][0].copy()
    score.update(title="probe",bpm=120,length=10,division=4,voices=[v])
    v.update(name="pair",steps=5,hits=2,rotation=-1,gate=100,pitches=[60,63,71],velocities=[81],pan=64)
    src=tmp/"edge.json"
    src.write_text(json.dumps(score))
    before=src.read_bytes()
    cli("render",src,tmp/"a")
    r=check_bundle(tmp/"a")
    assert [(int(a[2]),int(a[3]),int(a[4])) for a in r] == [(240,480,71),(480,840,60),(840,1080,63),(1080,1200,71)]
    cli("rotate",src,"pair",1,tmp/"rotated.json")
    assert src.read_bytes()==before
    cli("rotate",src,"pair",1,tmp/"rotated.json",good=False)
    after=json.loads((tmp/"rotated.json").read_text())
    assert after["voices"][0]["rotation"]==0
    cli("render",tmp/"rotated.json",tmp/"b")
    r=check_bundle(tmp/"b")
    assert [int(x[2]) for x in r] == [0,360,600,960]
    print("negative rotation and final gate clamp, non-destructive editing and new attacks: OK")
