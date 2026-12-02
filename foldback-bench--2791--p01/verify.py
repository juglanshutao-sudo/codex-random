"""Independent consumer check of recorded files. Run after bench.py run."""
import argparse
import csv
import itertools
import json
from collections import defaultdict
from math import ceil, gcd, isclose, isfinite
import struct
import wave
from pathlib import Path

import numpy as np

from foldback import METHODS


def require(condition, message):
    if not condition:
        raise ValueError(message)


EXPECTED = {
    (48000,16000): ((1600,4000,6000),(7200,7840),(9200,10500,13000)),
    (44100,16000): ((1600,4000,6000),(7200,7840),(9200,10500,13000)),
    (48000,44100): ((4410,11025,16540),(19845,21610),(22490,23040,23485))
}
PHASES = (.19,1.13)


def point(r):
    return (int(r["source_hz"]),int(r["target_hz"]),float(r["input_hz"]),
            float(r["phase_rad"]),r["method"])


def check_base(rows, summary):
    expected = {(src,dst,f,p,m):band for (src,dst),bands in EXPECTED.items()
                for band, freqs in zip(("pass","transition","stop"),bands)
                for f,p,m in itertools.product(freqs, PHASES, METHODS)}
    require(len(rows) == summary["rows"] == len(expected) and
            {point(r):r["band"] for r in rows} == expected, "matrix coverage")
    data = {point(r):r for r in rows}
    err, gain = [], []
    for (src,dst,f,p,m),r in data.items():
        require(all(isfinite(float(r[k])) for k in ("tone_db","total_db")), "nonfinite dB")
        require(float(r["output_hz"]) == abs(f-round(f/dst)*dst), "incorrect fold")
        if m == "long" and r["band"] == "pass":
            err.append(abs(float(r["tone_db"])))
        if m == "long" and r["band"] == "stop":
            gain.append(float(data[src,dst,f,p,"linear"]["total_db"])-float(r["total_db"]))
    require(isclose(max(err),summary["worst_pass_abs_db"],abs_tol=1e-10)
            and isclose(min(gain),summary["smallest_stop_advantage_db"],abs_tol=1e-10)
            and len(err)==summary["pass_cases"] and len(gain)==summary["stop_cases"],
            "recomputed extrema/counts differ")
    require(max(err)<.25 and min(gain)>=40 and not summary["violations"], "failed hypotheses")


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def check_study(out):
    raw = read_csv(out/"bandwidth.csv")
    edges = read_csv(out/"bandwidth-summary.csv")
    groups = defaultdict(list)
    edge_map = {}
    for r in raw:
        src,dst,f,p,m = point(r)
        require(all(isfinite(float(r[k])) for k in ("tone_db","total_db")), "invalid extension dB")
        require(abs(float(r["output_hz"])-abs(f-round(f/dst)*dst))<1e-6, "invalid extension fold")
        groups[src,dst,p,m].append(r)
    needed = {(a,b,p,m) for a,b in EXPECTED for p,m in itertools.product(PHASES,(*METHODS,"scipy-matched"))}
    require(set(groups)==needed and len(edges)==len(needed),"bandwidth group coverage")
    for edge in edges:
        src,dst = int(edge["source_hz"]),int(edge["target_hz"])
        key = src,dst,float(edge["phase_rad"]),edge["method"]
        require(key in needed and key not in edge_map,"duplicate bandwidth result")
        edge_map[key] = edge
        rows = groups[key]
        grid = {float(r["input_hz"]):r for r in rows}
        require(len(grid)==len(rows),"duplicate bandwidth frequency")
        original = {f for band in EXPECTED[src,dst] for f in band}
        ticks = (*range(400,681,20), *range(700,1051,5), *range(1060,1601,10))
        planned = {round(i*dst/10000)*5 for i in ticks}
        planned = {f for f in planned|original if f<src/2 and f != dst/2}
        require({f for f,r in grid.items() if r["grid_id"]=="v1"}==original
                and {f for f,r in grid.items() if r["grid_id"]=="extended"}==planned-original,
                "fixed grid or provenance mismatch")
        require(all(r["grid_id"] in ("v1","extended","edge-refine") for r in rows),"unknown point type")
        for metric,code in (("total_db","rms"),("tone_db","tone")):
            worst = max((grid[f] for f in sorted(planned) if f>dst/2),key=lambda r:float(r[metric]))
            require(isclose(float(worst[metric]),float(edge[f"max_stop_{code}_db"]),abs_tol=1e-9)
                    and float(worst["input_hz"])==float(edge[f"max_stop_{code}_hz"]),
                    "recomputed bandwidth stop extrema differ")
        low = float(edge["lower_hz"])
        require(low in grid and float(grid[low]["tone_db"])>-3 and low<dst/2,"invalid lower bracket")
        require(all(float(r["tone_db"])>-3 for f,r in grid.items() if f<low),"earlier threshold crossing")
        if edge["edge_status"]=="right-censored":
            require(not edge["upper_hz"] and low==max(f for f in planned if f<dst/2),"censoring error")
        else:
            high = float(edge["upper_hz"])
            require(edge["edge_status"]=="observed" and 0<high-low<=1 and high in grid
                    and float(grid[high]["tone_db"])<=-3, "invalid measured upper bracket")
        up,down = dst//gcd(src,dst),src//gcd(src,dst)
        costs = {"linear":2, "short":2*ceil(8*src/dst)+1, "long":2*ceil(32*src/dst)+1,
                 "scipy-matched":(64*down+1)/up}
        require(isclose(float(edge["mean_taps_per_output"]),costs[key[-1]]),"invalid support cost")
    for src,dst in EXPECTED:
        for p in PHASES:
            a, b = (edge_map[src,dst,p,m] for m in ("long","scipy-matched"))
            mid = lambda r: (float(r["upper_hz"])+float(r["lower_hz"]))/2
            require(abs(mid(a)-mid(b))<=3,"external baseline bandwidth not matched")
    return len(raw)


def verify(out):
    rows = read_csv(out/"measurements.csv")
    summary = json.loads((out/"verdict.json").read_text())
    check_base(rows,summary)
    study_count = check_study(out)
    base = {point(r):r for r in rows}
    for r in read_csv(out/"bandwidth.csv"):
        if r["grid_id"]=="v1" and r["method"] in METHODS:
            original = base[point(r)]
            require(all(isclose(float(r[k]),float(original[k]),abs_tol=1e-8)
                        for k in ("tone_db","total_db")), "V1 measurements changed in expanded matrix")
    for name in ("response.png","bandwidth.png"):
        png = (out/name).read_bytes()
        require(png.startswith(b"\x89PNG\r\n\x1a\n") and min(struct.unpack(">II",png[16:24]))>500, "chart")
    for scene, method in itertools.product(("two-tone","sweep"), ("source", *METHODS)):
        with wave.open(str(out/f"{scene}-{method}.wav")) as wav:
            fs = 48000 if method == "source" else 16000
            require((wav.getnchannels(),wav.getframerate(),wav.getnframes(),wav.getsampwidth())
                    == (1,fs,2*fs,2), f"PCM format: {scene} {method}")
            x = np.frombuffer(wav.readframes(wav.getnframes()), "<i2").astype(float)/32767
        require(.05 < max(abs(x)) < .5, "unexpected level")
        if scene == "two-tone":
            core = x[fs//4:fs//4+fs]
            tones = 2*np.abs(np.fft.rfft(core))/len(core)
            require(abs(tones[440]-.14) < .001, "reference tone level")
            if method == "source":
                require(abs(tones[13000]-.22)<.001, "source upper tone")
            if method == "short":
                require(tones[3000]<.0001, "short-kernel alias")
            if method == "linear":
                require(abs(tones[3000]-.22) < .001, "expected 3 kHz fold")
            if method == "long":
                require(tones[3000] < .0001, "unwanted 3 kHz fold")
    print(f"PASS: 144 base cases, {study_count} expanded raw readings, 24 edge/stop summaries,")
    print("recomputed extrema, external bandwidth match, identified grid, PNG header and dimensions,")
    print("8 PCM files, 2-second lengths, shared headroom, 440 Hz reference and 3 kHz alias.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=Path("results"))
    verify(parser.parse_args().out)
