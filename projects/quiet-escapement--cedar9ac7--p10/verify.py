"""Independently inspect the exported PCM and ledger; test variations at the CLI."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metric(x):
    return round(float(20*np.log10(max(1e-10, np.sqrt(np.mean(x*x))))), 2)


def inspect(score, album):
    manifest = json.loads((album/"session.json").read_text())
    for name, value in manifest["sha256"].items():
        assert digest(album/name) == value, name
    with wave.open(str(album/"master.wav")) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getcomptype()) == (2, 2, "NONE")
        assert w.getframerate() == manifest["sample_rate"] == score["sample_rate"]
        assert w.getnframes() == manifest["frames"]
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2)/32768.
    with (album/"events.csv").open() as f:
        rows = list(csv.DictReader(f))
    energy = score["spring"]["initial"]
    releases = holds = 0
    for e in rows:
        ring = score["rings"][e["ring"]]
        tooth = (ring["phase"]+int(e["step"])*ring["direction"]) % ring["teeth"]
        assert tooth in ring["pins"] and int(e["tooth"]) == tooth
        assert int(e["energy_in"]) == energy
        if e["ring"] == "winder":
            energy = min(score["spring"]["capacity"], energy+score["spring"]["wind_gain"])
        if e["ring"] == "reed":
            if energy < score["spring"]["cost"]:
                assert e["action"] == "held"
                holds += 1
            else:
                assert e["action"] == "release"
                energy -= score["spring"]["cost"]
                releases += 1
        assert int(e["energy_out"]) == energy
        assert abs(float(e["sec"])*manifest["sample_rate"]-int(e["frame"])) <= .025
    sr = manifest["sample_rate"]
    act_rms = [metric(pcm[round(c["start"]*sr):round(c["end"]*sr)]) for c in manifest["chapters"]]
    assert len(set(act_rms)) >= 3 and all(v > -50 for v in act_rms)
    assert max(act_rms) - min(act_rms) > 5
    assert 0.5 < np.max(abs(pcm)) < .85
    assert metric(pcm[-round(sr*.12):]) < -70
    assert np.std(pcm[:,0]-pcm[:,1]) > .005
    return dict(rows=len(rows), releases=releases, held=holds, end_energy=energy,
                rms_dbfs_by_act=act_rms, rms_channels=[metric(pcm[:,i]) for i in (0,1)],
                peak_sample=float(np.max(abs(pcm))), tail_rms_dbfs=metric(pcm[-round(sr*.12):]))


def run(score, out, *extra, ok=True):
    p = subprocess.run([sys.executable, str(ROOT/"render.py"), str(score), str(out), *extra],
                       text=True, capture_output=True)
    assert (p.returncode == 0) == ok, (p.stdout, p.stderr)
    return p


def main():
    score = json.loads((ROOT/"score.json").read_text())
    facts = inspect(score, ROOT/"album")
    with tempfile.TemporaryDirectory(prefix="cedar-p10-check-") as d:
        scratch = Path(d)
        copy = scratch/"repeat"
        run(ROOT/"score.json", copy)
        for name in ("master.wav", "events.csv", "session.json"):
            assert digest(copy/name) == digest(ROOT/"album"/name)
        assert "already exists" in run(ROOT/"score.json", copy, ok=False).stderr
        variant = scratch/"variant"
        run(ROOT/"score.json", variant, "--seed", "713")
        assert digest(variant/"master.wav") != digest(copy/"master.wav")
        with (variant/"events.csv").open() as f, (copy/"events.csv").open() as g:
            for a,b in zip(csv.DictReader(f),csv.DictReader(g),strict=True):
                assert a.pop("noise_seed") != b.pop("noise_seed") and a==b
        score["spring"]["initial"] = score["spring"]["wind_gain"] = 0
        altered = scratch/"altered.json"
        altered.write_text(json.dumps(score))
        run(altered, scratch/"unwound")
        with (scratch/"unwound"/"events.csv").open() as f:
            reeds = [row for row in csv.DictReader(f) if row["ring"]=="reed"]
        assert reeds and all(row["action"] == "held" for row in reeds)
        score["rings"]["pallet"]["pins"] = [999]
        altered.write_text(json.dumps(score))
        assert "pin" in run(altered, scratch/"bad", ok=False).stderr
        assert not (scratch/"bad"/"master.wav").exists()
    print(json.dumps(facts,indent=2))
    print("Passed: raw PCM, ledger replay, identical rerender, seed isolation, no wind, bad pin, overwrite guard.")

if __name__ == "__main__":
    main()
