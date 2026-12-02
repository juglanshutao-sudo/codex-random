"""Rebuild masters, decode released PCM, and measure independent audio tests."""
import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from intermezzo import RATE, check, render, write_wav
from make_demo import ROOT, build

def require(condition, message):
    if not condition:
        raise ValueError(message)

def decode(path):
    with wave.open(str(path), "rb") as wav:
        require(wav.getparams()[:3] == (2,2,RATE), f"unexpected format {path}")
        n = wav.getnframes()
        data = np.frombuffer(wav.readframes(n), dtype="<i2").reshape(-1,2)/32768
        require(len(data) == n, "truncated data")
        return data

def db(x):
    return 20 * np.log10(max(float(x), 1.e-12))

def rms(signal):
    return np.sqrt(np.mean(signal ** 2))

def band(signal, hz, start):
    data = signal[int(start*RATE):int(start*RATE)+int(.1*RATE)].mean(axis=1)
    window = np.hanning(len(data))
    phase = -2j*np.pi*hz*np.arange(len(data))/RATE
    return 2*abs(np.sum(data*window*np.exp(phase)))/sum(window)

def pcm_experiment(tmp):
    f = 440*2**(-7/12)
    stiff = .000065 * 2**((62-56)/36)
    second = 2*f*math.sqrt((1+4*stiff)/(1+stiff))
    rows = []
    signals = {}
    for tag, mat, x, key in [("open","",0,"D4"),("half","felt",.5,"D4"),("quarter","felt",.25,"D4"),("metal","metal",.32,"D4"),("off_key","felt",.25,"A4")]:
        p = [dict(material=mat,low=key,high=key,x=x,strength=.9)] if mat else []
        score = dict(title="Probe",tempo=60,a4=440,states=[dict(beat=0,cue=tag,placements=p)],notes=[[0,"D4",2,.72]])
        path = tmp / (tag+".wav")
        write_wav(path, render(score))
        sig = decode(path)
        signals[tag] = sig
        e, l = band(sig, second, .15), band(sig, second, .65)
        rows.append(dict(state=tag,x=x,mode2_early_dbfs=round(db(e),3),mode2_late_dbfs=round(db(l),3),mode2_loss_db=round(db(l/e),3),metal_band_dbfs=round(db(band(sig,2.71*f,.15)),3)))
    require(abs(rows[1]["mode2_loss_db"]-rows[0]["mode2_loss_db"]) < 1, "node mismatch")
    require(rows[1]["mode2_loss_db"]-rows[2]["mode2_loss_db"] > 12, "felt position is ineffective")
    require(rows[3]["metal_band_dbfs"]-rows[0]["metal_band_dbfs"] > 18,"secondary resonance missing")
    require(np.array_equal(signals["open"],signals["off_key"]),"off-register effect")
    # Introduce a material between attacks: the surviving string must react.
    score["states"]=[dict(beat=0,cue="open",placements=[]),dict(beat=.5,cue="touch",placements=[dict(material="felt",low="D4",high="D4",x=.25,strength=.9)])]
    write_wav(tmp/"touch.wav",render(score))
    touch=decode(tmp/"touch.wav")
    require(np.array_equal(touch[:RATE//2], signals["open"][:RATE//2]),"pre-echo of preparation")
    require(band(touch,second,.85)<.20*band(signals["open"],second,.85),"held string ignored new felt")
    return rows

def compare(tmp):
    build(tmp/"rebuilt")
    hashes={}
    for path in sorted((ROOT/"demo").iterdir()):
        if path.is_file():
            require((tmp/"rebuilt"/path.name).read_bytes()==path.read_bytes(),f"rebuild mismatch: {path.name}")
            hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    score=json.loads((ROOT/"scores/intermezzo.json").read_text())
    prepared,bare=[decode(ROOT/"demo"/n) for n in ("intermezzo.wav","unprepared.wav")]
    states=score["states"]
    starts=[round(s["beat"]*60/score["tempo"]*RATE) for s in states]
    sections=[]
    for i,a in enumerate(starts):
        z=starts[i+1] if i+1<len(starts) else len(prepared)
        sig=prepared[a:z]
        sections.append(dict(cue=states[i]["cue"],seconds=round(a/RATE,4),rms_l_dbfs=round(db(rms(sig[:,0])),2),rms_r_dbfs=round(db(rms(sig[:,1])),2),onset_50ms_dbfs=round(db(rms(sig[:RATE//20])),2),difference_rms_dbfs=round(db(rms(sig-bare[a:z])),2)))
        require(rms(sig[:RATE//20])>0.0002,"silent section entrance")
    require(np.array_equal(prepared[:starts[1]],bare[:starts[1]]),"initial clean pair differs")
    require(all(s["difference_rms_dbfs"]>-55 for s in sections[1:5]),"inaudible material section")
    require(0.10 < abs(prepared).max() < .99,"release gain out of range")
    require(rms(prepared[:,0]-prepared[:,1])>.001,"collapsed stereo")
    phrase=[(b,k,h,v) for b,k,h,v in score["notes"] if b<5 and k[-1] in ("4","5")]
    require(len(phrase)==6,"theme missing")
    for start in (12,26):
        sequel=[(round(b-start,2),k,h,v) for b,k,h,v in score["notes"] if start<=b<start+5 and k[-1] in ("4","5")]
        require(sequel==phrase,"theme changed between returns")
    # Exercise the public entry point, alternate tuning, invalid ranges and boundary inputs.
    cmd=[sys.executable,str(ROOT/"intermezzo.py")]
    subprocess.run(cmd+[str(ROOT/"scores/postcard.json"),str(tmp/"custom.wav")],check=True,stdout=subprocess.DEVNULL)
    require(rms(decode(tmp/"custom.wav"))>.005,"custom score silent")
    invalid=json.loads((ROOT/"scores/postcard.json").read_text())
    invalid["states"][1]["placements"][0]["x"]=1.5
    bad=tmp/"bad.json"
    bad.write_text(json.dumps(invalid))
    result=subprocess.run(cmd+[str(bad),str(tmp/"invalid.wav")],capture_output=True)
    require(result.returncode==2 and b"string coordinate" in result.stderr and not (tmp/"invalid.wav").exists(),"invalid position accepted")
    v0=tmp/"v0"
    subprocess.run([sys.executable,str(ROOT/"v0/probe.py"),str(v0)],check=True,stdout=subprocess.DEVNULL)
    for name in ("node-probe.wav","measurements.csv"):
        require((v0/name).read_bytes()==(ROOT/"v0"/name).read_bytes(),"V0 probe changed")
    return dict(rate=RATE,frames=len(prepared),peak_dbfs=round(db(abs(prepared).max()),3),sections=sections,sha256=hashes)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence",type=Path,help="write the decoded measurements here")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        meta=compare(tmp)
        rows=pcm_experiment(tmp)
    if args.evidence:
        args.evidence.mkdir(parents=True,exist_ok=True)
        (args.evidence/"release.json").write_text(json.dumps(meta,indent=2)+"\n")
        with (args.evidence/"pcm-probes.csv").open("w",newline="") as dest:
            writer=csv.DictWriter(dest,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(f"PASS · {meta['frames']/RATE:.3f} s stereo, peak {meta['peak_dbfs']} dBFS; full rebuild, 6 cues, custom score, invalid input and 5 decoded probes")
    for row in rows:
        print(f"{row['state']:8s}   2nd-mode decay {row['mode2_loss_db']:7.3f} dB   metal band {row['metal_band_dbfs']:7.3f} dBFS")

if __name__ == "__main__":
    main()
