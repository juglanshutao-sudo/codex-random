"""Audit the bundled edition and exercise public rendering paths in temporary folders."""
import argparse
import copy
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np

from render import BASE, hydrology, itinerary, validate


def wav(path):
    with wave.open(str(path)) as file:
        assert (file.getnchannels(),file.getsampwidth()) == (2,2)
        rate = file.getframerate()
        return rate,np.frombuffer(file.readframes(file.getnframes()),"<i2").reshape(-1,2)


def render_cli(out, *extra):
    return subprocess.run([sys.executable,str(BASE/"render.py"),"--out",str(out),*extra],
                          capture_output=True,text=True,check=True).stdout.strip()


def rms(x):
    return float(np.sqrt(np.mean(x.astype(float)**2)))


def playback(path, capture):
    env = dict(os.environ, SDL_AUDIODRIVER="disk",SDL_DISKAUDIOFILE=str(capture))
    proc = subprocess.run(["ffplay","-hide_banner","-nostats","-nodisp","-autoexit","-loglevel","info",str(path)],
                          env=env,capture_output=True,check=True,timeout=70)
    rate, pcm = wav(path)
    reference = pcm.tobytes()
    actual = capture.read_bytes()
    nonzero = np.flatnonzero(np.any(pcm != 0,axis=1))
    segment = reference[4*nonzero[0]:4*(nonzero[-1]+1)]
    start = actual.find(segment)
    assert start >= 0 and len(actual) >= (len(pcm)-2*rate)*4
    assert not any(actual[:start]) and not any(actual[start+len(segment):])
    return {"player":"ffplay / SDL disk audio driver", "returncode":proc.returncode,
            "audio_frames_captured":len(actual)//4, "first_to_last_nonzero_frames_matched":int(nonzero[-1]-nonzero[0]+1),
            "device_padding_frames":int(start//4-nonzero[0]),"capture_sha256":hashlib.sha256(actual).hexdigest()}


def verify(play):
    out = BASE/"edition"
    scene = json.loads((out/"performance.json").read_text())
    seed = scene["seed"]
    manifest = json.loads((out/"manifest.json").read_text())
    for name,digest in manifest["sha256"].items():
        assert hashlib.sha256((out/name).read_bytes()).hexdigest() == digest, name
    rate, pcm = wav(out/"rain-vessels.wav")
    assert len(pcm) == manifest["frames"] and rate == scene["sample_rate"]
    assert np.max(np.abs(pcm.astype(int))) < 30000 and not np.any(pcm[-rate:])
    with (out/"events.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == manifest["drops"]
    summary = {"seed":seed,"sha256":manifest["sha256"]["rain-vessels.wav"],"frames":len(pcm),
               "rate":rate,"drops":len(rows),"vessels":{},"sections":[]}
    tracks = []
    for v in scene["vessels"]:
        decoded = subprocess.check_output(["ffmpeg","-v","error","-i",str(out/"stems"/(v["id"]+".flac")),
                                           "-f","s16le","-acodec","pcm_s16le","-"])
        track = np.frombuffer(decoded,"<i2").reshape(-1,2).astype(int)
        assert track.shape == pcm.shape
        left, right = (rms(track[:,i]) for i in (0,1))
        assert (left-right)*v["pan"] < 0 if v["pan"] != 0 else left == right
        hits = [r for r in rows if r["vessel"] == v["id"]]
        assert hits and all(0 <= float(r["fill_before"]) <= float(r["fill_after"]) <= 1 for r in hits)
        tracks.append(track)
        summary["vessels"][v["id"]] = {"drops":len(hits),"left_rms_lsb":left,"right_rms_lsb":right,
                                       "max_fill":max(float(r["fill_after"]) for r in hits)}
    error = int(np.max(np.abs(sum(tracks) - pcm)))
    assert error <= math.ceil(len(tracks)/2)
    summary["max_stem_sum_error_lsb"] = error
    start = 0
    for section in scene["sections"]:
        sec = pcm[round(start*rate):round(section["end"]*rate)]
        summary["sections"].append({"name":section["name"],"rms_dbfs":20*math.log10(rms(sec)/32768),
                                    "drops":sum(r["section"] == section["name"] for r in rows)})
        start = section["end"]
    records, spans = itinerary(scene,seed)
    alternate, _ = itinerary(scene,seed+1)
    assert [r["time"] for r in records] != [r["time"] for r in alternate]
    assert {x["state"] for x in spans} == {"sheet","mist"}
    # A fixed on-the-rim impact into a leaky, nearly full toy vessel.
    bound = copy.deepcopy(scene)
    bound["vessels"][0].update(initial=0.99,capacity=0.2,leak_per_s=3)
    fabricated = [dict(id=i+1,sample=i*4*rate,vessel="glaze",volume=0.5,contact=0.2,
                       section="boundary",state="mist",origin="eave",grain_seed=5) for i in range(2)]
    h = hydrology(bound,fabricated)
    assert h[0]["fill_after"] == 1 and h[0]["overflow"] > 0 and h[1]["fill_before"] < 0.00001
    summary["boundary"] = {"first_overflow":h[0]["overflow"],"level_after_four_seconds":h[1]["fill_before"]}
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        render_cli(tmp/"repeat","--scene",str(out/"performance.json"))
        rerender = json.loads((tmp/"repeat"/"manifest.json").read_text())
        assert rerender == manifest
        summary["identical_recipe_files"] = len(rerender["sha256"])
        quiet = copy.deepcopy(scene)
        quiet["eave_drops"] = []
        for s in quiet["sections"]:
            s["rates"] = [0,0]
        cfg = tmp/"silent.json"
        cfg.write_text(json.dumps(quiet))
        render_cli(tmp/"silence","--scene",str(cfg))
        assert not wav(tmp/"silence"/"rain-vessels.wav")[1].any()
        assert len((tmp/"silence"/"events.csv").read_text().splitlines()) == 1
        summary["zero_arrivals_pcm_nonzero"] = 0
        bad = copy.deepcopy(scene)
        bad["sections"][0]["end"] = scene["duration_s"] + 1
        try:
            validate(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("section past end accepted")
        if play:
            summary["playback"] = playback(out/"rain-vessels.wav",tmp/"playback.raw")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--playback",action="store_true",help="real-time ffplay run through SDL disk sink")
    parser.add_argument("--report",type=Path,help="optional path for the observed report")
    args = parser.parse_args()
    result = json.dumps(verify(args.playback),indent=2,ensure_ascii=False) + "\n"
    if args.report:
        args.report.write_text(result)
    print(result,end="")
