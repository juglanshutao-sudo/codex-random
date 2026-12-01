"""Measure decoded PCM, with events located by the exported score's sample frames."""
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
root=Path(__file__).resolve().parents[1]
audio=root/"editions/407-night-call.wav"
score=json.loads((root/"editions/407-score.json").read_text())
data=subprocess.check_output(["ffmpeg","-v","error","-i",str(audio),"-f","f32le","-acodec","pcm_f32le","-"])
x=np.frombuffer(data,dtype="<f4").reshape((-1,2))
assert len(x)==score["frames"]
rate=score["rate"]
def frequencies(kind,count):
    e=next(e for e in score["events"] if e["kind"]==kind)
    a=x[e["frame"]+1000:e["frame"]+1000+rate//2,0]
    power=np.abs(np.fft.rfft(a*np.hanning(len(a))))
    return sorted((np.argsort(power)[-count:]*rate/len(a)).tolist())
def stereo(kind, start, stop):
    e=next(e for e in score["events"] if e["kind"]==kind)
    a=x[e["frame"]+start:e["frame"]+stop]
    return float(10*np.log10((a[:,0]**2).sum()/(a[:,1]**2).sum()))
result={"frames":len(x),"seconds":len(x)/rate,"peak":float(np.abs(x).max()),
        "RMS":np.sqrt((x**2).mean(axis=0)).tolist(),"dialHz":frequencies("dial",2),
        "ringHz":frequencies("ring",2),"firstPulseLeftMinusRightDb":stereo("pulse",0,440),
        "huntLeftMinusRightDb":stereo("hunt",0,360),"final100msPeak":float(np.max(np.abs(x[-2400:]))),
        "sha256":hashlib.sha256(audio.read_bytes()).hexdigest()}
assert result["dialHz"]==[350,440] and result["ringHz"]==[440,480]
assert result["peak"]<.99 and min(result["RMS"])>.01
assert result["firstPulseLeftMinusRightDb"]>5 and result["huntLeftMinusRightDb"]< -4
assert result["final100msPeak"]==0
(root/"evidence/decoded-audio.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
