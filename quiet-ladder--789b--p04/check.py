"""Check the exported data, archived measurements, quantizer invariants and hypotheses."""
import csv
import gzip
import json
import math
import sys
import wave
from pathlib import Path

import numpy as np

from experiment import METHODS, N, PHASES, RATE, ROOT, compress, decode, encode, expand, measure


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def invariants():
    grid = np.linspace(-1, 1, 32001)
    assert np.max(np.abs(expand(compress(grid))-grid)) < 2e-15
    for method in METHODS:
        ids = np.arange(256)
        codebook = decode(ids, method)
        assert np.array_equal(encode(codebook,method), ids)
        assert np.all(codebook == -codebook[::-1])
        assert (np.diff(codebook) > 0).all()
        assert np.all(np.diff(encode(grid,method).astype(int)) >= 0)
        np.testing.assert_array_equal(encode([-2,-1,0,1,2],method), [0,0,128,255,255])
        assert codebook[0] == -1 and codebook[-1] == 1
        assert measure(np.zeros(32),method)["sqnr_db"] is None
        assert measure(np.ones(32),method)["sqnr_db"] == math.inf
        for bad in ([np.nan], [np.inf]):
            np.testing.assert_raises(ValueError, encode, bad, method)
        for bad in ([-1], [256], [0.5]):
            np.testing.assert_raises(ValueError, decode, bad, method)


def check_export(d):
    with gzip.open(d/"mixed-samples.csv.gz", "rt") as fh:
        mixed = list(csv.DictReader(fh))
    x = np.array([float(r["input_fs"]) for r in mixed])
    assert [int(r["index"]) for r in mixed] == list(range(len(x)))
    assert len(x) == 5*N
    for method in ("original", *METHODS):
        y = x
        if method != "original":
            ids = np.array([int(r[method+"_code"]) for r in mixed])
            np.testing.assert_array_equal(encode(x,method), ids)
            y = decode(ids,method)
        with wave.open(str(d/f"listen-{method}.wav"),"rb") as w:
            assert (w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()) == (len(x),1,2,RATE)
            output = np.frombuffer(w.readframes(len(x)), dtype="<i2").astype(float)
        assert np.max(np.abs(output - y*(32767/2))) <= .50000000001
    for r in read(d/"mixed-metrics.csv"):
        part = [i for i,v in enumerate(mixed) if r["segment"] == "entire" or r["segment"] == v["segment"]]
        code = np.array([int(mixed[i][r["method"]+"_code"]) for i in part])
        mse = np.mean((x[part]-decode(code,r["method"]))**2)
        assert math.isclose(mse,float(r["mse"]), rel_tol=2e-12)


def check_results(d):
    sweep = read(d/"sweep.csv")
    rows = read(d/"levels.csv")
    assert len(sweep) == 79*PHASES*2
    assert len({(r["peak_dbfs"],r["phase_index"],r["method"]) for r in sweep}) == len(sweep)
    for r in sweep:
        assert math.isclose(float(r["mse"]), float(r["clip_mse"])+float(r["inrange_coding_mse"]),
                            rel_tol=1e-11,abs_tol=1e-20)
        assert float(r["error_p05"]) <= float(r["error_p50"]) <= float(r["error_p95"])
    for r in rows:
        level, gain = int(r["peak_dbfs"]), float(r["mulaw_minus_linear_db"])
        if level <= -48:
            assert gain > 0
        if -3 <= level <= 0:
            assert gain < 0
        if level == 3:
            a = 10**(level/20)
            assert abs(float(r["overload_fraction"]) - 2*math.acos(1/a)/math.pi) < .001
            assert abs(gain) < .1
    return len(sweep)


def compare_csv(new, archived):
    actual, expected = read(new), read(archived)
    assert len(actual) == len(expected)
    for a, e in zip(actual,expected):
        assert a.keys() == e.keys()
        for k in a:
            if a[k] == e[k]:
                continue
            assert math.isclose(float(a[k]),float(e[k]),rel_tol=1e-9,abs_tol=1e-12), (k,a[k],e[k])


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    invariants()
    check_export(dest)
    count = check_results(dest)
    archive = ROOT/"evidence"
    for name in ["levels.csv","sweep.csv","mixed-metrics.csv"]:
        compare_csv(dest/name, archive/name)
    assert json.loads((dest/"run.json").read_text())["sources"] == json.loads((archive/"run.json").read_text())["sources"]
    # Reopen archived media as well, independently of generated copies.
    check_export(archive)
    print(f"PASS · 512 code centres, endpoints, invalid inputs, silence, {count} paired trial rows,"
          " clipping identity, three decoded WAV files and archived numeric tables.")
