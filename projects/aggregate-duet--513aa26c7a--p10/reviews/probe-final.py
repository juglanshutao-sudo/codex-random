"""Independent A/B frame timing + PCM round trip in the project directory."""
import csv,json,subprocess,sys,tempfile,wave
from array import array
from pathlib import Path

def cli(*args):
    return subprocess.run([sys.executable,"-B","duet.py",*map(str,args)],text=True,capture_output=True)
def pcm(p):
    with wave.open(str(p)) as w:
        assert w.getparams()[:3]==(2,2,32000)
        return w.readframes(w.getnframes())
def frame(bpm,tick):
    return round(tick*round(60_000_000/bpm)*32000/(480*1_000_000))
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp); source=Path("examples/bridge.json"); b=d/"B.json"
    score=json.loads(source.read_text())
    score["bpm"]=151
    score["sections"][0]["half_beats"]=[4,2]
    score["sections"][1]["half_beats"]=[2,5]
    score["sections"][1]["lower_rhythm"]=[5,1,2,3,1,2]*2
    b.write_text(json.dumps(score))
    out=d/"comparison"; assert cli("compare",source,b,2,out,"--voice","lower").returncode==0
    comp=json.loads((out/"comparison.json").read_text())
    solo=pcm(out/"lower-ab.wav"); duet=pcm(out/"duet-ab.wav"); assert solo!=duet
    assert len(solo)==len(duet)
    notes=list(csv.DictReader((out/"notes.tsv").open(),delimiter="\t"))
    for n,(src,bpm) in enumerate(((source,112),(b,151))):
        take=comp["takes"][n]
        entry=frame(bpm,2880); finish=frame(bpm,6240)
        assert take["clip_frames"]==finish-entry
        assert cli("render",src,d/f"render{n}").returncode==0
        full=pcm(d/f"render{n}"/"duet.wav")
        offset=take["clip_start_frame"]
        assert duet[offset*4:(offset+finish-entry)*4]==full[entry*4:finish*4]
        for row in notes:
            prefix="AB"[n]
            t=int(row[prefix+"_tick"])
            assert int(row[prefix+"_ab_frame"])==offset+frame(bpm,2880+t)-entry
    first,second=comp["takes"]
    start=first["clip_frames"]; end=second["clip_start_frame"]
    assert end-start==16000 and not any(duet[start*4:end*4]) and not any(solo[start*4:end*4])
    print("duet samples equal source WAV excerpts for both versions; section 2, tempi 112,151",[(t["clip_start_frame"],t["clip_frames"]) for t in comp["takes"]])
    print("solo and duet differ, same length, silence",end-start,"frames; all",len(notes)*2,"TSV offsets agree")
    for name in ("duet-ab.wav","lower-ab.wav"):
        p=subprocess.run(["ffmpeg","-loglevel","error","-i",str(out/name),"-f","null","-"],capture_output=True)
        assert p.returncode==0
    score["row"]=list(reversed(score["row"])); b.write_text(json.dumps(score))
    invalid=cli("compare",source,b,2,d/"bad","--voice","lower")
    print("different row",invalid.returncode,invalid.stderr.strip(),"output exists",(d/"bad").exists())
    assert invalid.returncode==2 and not (d/"bad").exists()
