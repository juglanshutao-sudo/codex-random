"""Run in the project root. Inspect audibility and score/MIDI boundaries without importing the app."""
from array import array
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave

def cli(*args):
    return subprocess.run([sys.executable,"-B","duet.py",*map(str,args)],text=True,capture_output=True)

def midi_notes(path):
    raw=path.read_bytes()
    pos=14
    voices=[[],[]]
    def vlq(i):
        n=0
        while True:
            b=raw[i]
            i+=1
            n=n*128+(b&127)
            if b<128:
                return n,i
    while pos<len(raw):
        assert raw[pos:pos+4]==b"MTrk"
        end=pos+8+int.from_bytes(raw[pos+4:pos+8],"big")
        pos+=8
        tick=0
        while pos<end:
            delta,pos=vlq(pos)
            tick+=delta
            kind=raw[pos]
            pos+=1
            if kind==255:
                size,pos=vlq(pos+1)
                pos+=size
            elif kind>>4==12:
                pos+=1
            else:
                note,velocity=raw[pos:pos+2]
                pos+=2
                if kind>>4==9 and velocity:
                    voices[kind&15].append((tick,note))
    return voices

def pcm(path):
    with wave.open(str(path)) as w:
        a=array("h")
        a.frombytes(w.readframes(w.getnframes()))
        if sys.byteorder!="little":
            a.byteswap()
        return a,w.getframerate()

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    base=json.loads(Path("examples/bridge.json").read_text())
    result=cli("pairs","examples/bridge.json",1)
    options=[line.split()[0] for line in result.stdout.splitlines()]
    print("first section pairs",options)
    locked=root/"new.json"
    assert cli("lock","examples/bridge.json",1,"I9",locked).returncode==0
    edited=json.loads(locked.read_text())
    edited["sections"][0]["upper_rhythm"]=[2,4,1,1,1,2]*2
    locked.write_text(json.dumps(edited))
    out=root/"custom"
    assert cli("render",locked,out).returncode==0
    voices=midi_notes(out/"duet.mid")
    for i in (0,6,12,18):
        assert voices[0][i][0]==voices[1][i][0]
        assert sorted(p%12 for v in voices for _,p in v[i:i+6])==list(range(12))
    a,hz=pcm(out/"duet.wav")
    played=subprocess.run(["ffplay","-nodisp","-autoexit","-nostats","-loglevel","error",str(out/"duet.wav")],
        env={**__import__("os").environ,"SDL_AUDIODRIVER":"dummy"},capture_output=True,timeout=12)
    print("custom take",len(a)//2,hz,"Hz, peak", max(map(abs,a)),"MIDI boundaries",[voices[0][i][0] for i in (0,6,12,18)],"ffplay dummy rc",played.returncode)
    duplicate=root/"duplicate.json"
    edited["row"][0]=edited["row"][1]
    duplicate.write_text(json.dumps(edited))
    bad=cli("render",duplicate,root/"invalid")
    print("bad row",bad.returncode,bad.stderr.strip())
    section=base["sections"][0]
    base["sections"]=[section]
    base["row"]=list(range(12))
    base["bpm"]=240
    section.update(upper="P0",lower="P6",half_beats=[1,1])
    for v in ["upper","lower"]:
        section[v+"_rhythm"]=[1,32,32,32,32,32]*2
        section[v+"_range"]=[0,11]
    edge=root/"edge.json"
    edge.write_text(json.dumps(base))
    small=root/"edge-out"
    take=cli("render",edge,small)
    print("boundary render",take.returncode)
    v=midi_notes(small/"duet.mid")
    a,hz=pcm(small/"duet.wav")
    next_onset=v[0][1][0]
    frames=round(next_onset*hz*60/(480*240))
    head=a[:frames*2]
    print("first pitches",[p[0][1] for p in v],"next onset",next_onset,"ticks",frames,"frames", "max abs in first slot", max(map(abs,head)), "whole take peak",max(map(abs,a)))
