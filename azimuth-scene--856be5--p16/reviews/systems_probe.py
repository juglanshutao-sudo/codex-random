"""Independent PCM and CLI checks by /root/systems_panel. Optional project-root argument."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]


def write_wave(path,rows,channels=1,rate=8000):
    with wave.open(str(path),"wb") as f:
        f.setparams((channels,2,rate,0,"NONE","not compressed"))
        f.writeframes(b"".join(struct.pack("<"+"h"*channels,*row) for row in rows))


def read_wave(path):
    with wave.open(str(path)) as f:
        return list(struct.iter_unpack("<hh",f.readframes(f.getnframes())))


def run(name,block):
    return subprocess.run([sys.executable,"-B",str(root/"azimuth.py"),str(scene),str(d/name),"--block",str(block)],capture_output=True)


with tempfile.TemporaryDirectory() as directory:
    d=Path(directory)
    scene,bank=d/"scene.json",d/"bank.json"
    x=[1500,-5000,750,8000,6000,-1000,13000]
    ir=[[(16000,0),(-500,8000),(3000,1000)],[(0,12000),(9000,-1000)]]
    write_wave(d/"x.wav",[(v,) for v in x])
    for i,h in enumerate(ir):
        write_wave(d/f"ir{i}.wav",h,2)
    bank_doc={"provenance":"synthetic","credit":"systems independent test","directions":[{"deg":350,"stereo":"ir0.wav"},{"deg":10,"stereo":"ir1.wav"}]}
    bank.write_text(json.dumps(bank_doc))
    doc={"source":"x.wav","bank":"bank.json","keyframes":[{"time":0,"deg":350},{"time":4/8000,"deg":10}]}
    scene.write_text(json.dumps(doc))
    outputs=[]
    for block in (2,7):
        name=f"b{block}"
        proc=run(name,block)
        assert proc.returncode==0,proc.stderr
        outputs.append(read_wave(d/name/"stereo.wav"))
        report=json.loads((d/name/"report.json").read_text())
        assert report["stereo_sha256"]==sha256((d/name/"stereo.wav").read_bytes()).hexdigest()
        print("reopened",block,report["output_frames"],report["tail_frames"],report["active_output_frames_by_degree"])
    expected=[]
    for n in range(len(x)+2):
        mix=min(1,n/4)
        stereo=[]
        for ch in range(2):
            vals=[sum(x[n-k]*h[k][ch] for k in range(len(h)) if 0<=n-k<len(x))/32768 for h in ir]
            stereo.append(round(vals[0]*(1-mix)+vals[1]*mix))
        expected.append(tuple(stereo))
    print("PCM oracle",expected,"max errors",[max(abs(a-b) for frame,ref in zip(out,expected) for a,b in zip(frame,ref)) for out in outputs])
    if shutil.which("ffprobe"):
        print("external decoder", subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=sample_rate,codec_name,channels,duration_ts","-of","csv=p=0",str(d/"b2/stereo.wav")]).decode().strip())
    prev=(d/"b2/stereo.wav").read_bytes()
    print("existing destination",run("b2",4).returncode,"bytes preserved",prev==(d/"b2/stereo.wav").read_bytes())
    scene.write_text('{"source":"x.wav","bank":"bank.json","keyframes":[{"time":0,"deg":350,"deg":10}]}')
    ret=run("duplicate",2)
    print("conflicting keys",ret.returncode,"published",(d/"duplicate").exists(),"stderr",ret.stderr.decode().strip())
    if (d/"duplicate/report.json").exists():
        print("reported track",json.loads((d/"duplicate/report.json").read_text())["scene"]["keyframes"])
    scene.write_text(json.dumps(doc))
    write_wave(d/"ir0.wav",ir[0],2,rate=16000)
    ret=run("wrongrate",4)
    print("rate mismatch",ret.returncode,"published",(d/"wrongrate").exists(),ret.stderr.decode().strip())

    if shutil.which("ffmpeg"):
        excitation=[(16384,)]+[(0,)]*2047
        response=[(16384,0),(0,8192),(2048,-4096)]+[(0,0)]*1021
        write_wave(d/"x.wav",excitation)
        write_wave(d/"ir0.wav",response,2)
        doc["keyframes"]=[{"time":0,"deg":350}]
        scene.write_text(json.dumps(doc))
        ours=run("static-check",128)
        assert ours.returncode==0,ours.stderr
        ff=subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(d/"x.wav"),"-i",str(d/"ir0.wav"),"-filter_complex","[0:a][1:a]headphone=map=FC:type=time:gain=3","-c:a","pcm_s16le",str(d/"ff.wav")],capture_output=True)
        assert ff.returncode==0,ff.stderr
        a,b=read_wave(d/"static-check/stereo.wav"),read_wave(d/"ff.wav")
        print("FFmpeg headphone static overlap",len(b),"frames; first 3",a[:3],b[:3],"max PCM error",max(abs(av-bv) for aa,bb in zip(a,b) for av,bv in zip(aa,bb)),"renderer tail",len(a)-len(b))
