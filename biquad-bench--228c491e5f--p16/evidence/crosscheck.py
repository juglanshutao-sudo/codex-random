"""Independent exact arithmetic, exhaustive small word and SciPy cross-checks."""
from collections import Counter
from fractions import Fraction
from itertools import product
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from model import Format, analyze, step


def bounded(value, bits, policy):
    if policy == "saturate":
        return min(2**(bits-1)-1,max(-2**(bits-1),value))
    low_bits = value & (2**bits-1)
    return low_bits - 2**bits if low_bits & 2**(bits-1) else low_bits


def oracle(c, row, x, rounding, policy, width=None):
    samples = [x,*row]
    terms = [w*s for w,s in zip(c[:3]+[-c[3],-c[4]],samples)]
    acc = 0
    for term in terms:
        acc += term
        if width:
            acc = bounded(acc,width,policy)
    exact = Fraction(acc,4)
    rounded = {"nearest_even":round,"floor":math.floor,"toward_zero":int}[rounding](exact)
    return bounded(rounded,3,policy)


def rotate(cycle):
    start = cycle.index(min(cycle))
    return tuple(cycle[start:]+cycle[:start])


def exact_checks():
    codes = [3,-3,2,3,-2]
    modes = ["nearest_even","floor","toward_zero"]
    fmt = Format(3,1)
    ntransitions = nseeds = 0
    for mode, policy, width in product(modes,["saturate","wrap"],[None,4]):
        acc = Format(width,0) if width else None
        for x,x1,x2,y1,y2 in product(range(-4,4),repeat=5):
            row = (x1,x2,y1,y2)
            _, y, _ = step([codes],(row,),x,fmt,2,mode,policy,acc)
            assert y == oracle(codes,row,x,mode,policy,width), (x,row,mode,policy,width)
            ntransitions += 1
        config = dict(sos=[[.75,-.75,.5,1,.75,-.5]],coeff_format=[4,2],state_format=[3,1],
                      input_codes=[],census=True,rounding=mode,overflow=policy)
        if width:
            config["accumulator_bits"] = width
        result = analyze(config)["census"]
        basins, farthest = Counter(), {}
        for seed in product(range(-4,4),repeat=2):
            chain = []
            node = seed
            while node not in chain:
                chain.append(node)
                v = oracle(codes,(0,0,*node),0,mode,policy,width)
                node = (v,node[0])
            entry = chain.index(node)
            cycle = rotate(chain[entry:])
            basins[cycle] += 1
            farthest[cycle] = max(farthest.get(cycle,0), entry)
            nseeds += 1
        measured = {tuple(map(tuple,r["cycle_y_codes"])):(r["basin_size"],r["max_transient"])
                    for r in result["orbits"]}
        assert measured == {c:(b,farthest[c]) for c,b in basins.items()}
    print(f"Exact Fraction oracle: {ntransitions} transitions matched "
          "(all input and four delay codes, 3-bit state, 12 arithmetic configurations).")
    print(f"Naive history replay: {nseeds} initial output-history trials matched every basin, "
          "canonical cycle and maximum transient.")


def scipy_checks():
    import numpy as np
    import scipy
    from scipy import signal
    print(f"Runtime: Python {sys.version.split()[0]}, SciPy {scipy.__version__}, NumPy {np.__version__}")
    case = json.loads((ROOT/"examples"/"crossover.json").read_text())
    case["sos"][0] = [2*x for x in case["sos"][0]]
    case.update(input_codes=[16384]+[0]*127,zero_budget=0,response_intervals=256)
    rng = np.random.default_rng(127)
    inputs = [case["input_codes"], rng.integers(-16000,16001,257).tolist()]
    max_signal = max_gain = 0
    for stimulus in inputs:
        case["input_codes"] = stimulus
        report = analyze(case)
        x = np.asarray(stimulus)/32768
        for which in ("ideal", "quantized"):
            if which == "ideal":
                sos = np.array(case["sos"])
                sos /= sos[:,3,None]
                output_field = "ideal_output_real"
            else:
                sos = np.array([r["quantized_values"][:3]+[1]+r["quantized_values"][3:]
                                for r in report["sections"]])
                output_field = "quantized_linear_output_real"
            reference = signal.sosfilt(sos,x)
            actual = [r[output_field] for r in report["trace"]]
            max_signal = max(max_signal,np.max(np.abs(reference-actual)))
            grid = [2*np.pi*r["cycles_per_sample"] for r in report["response"]]
            _, h = signal.freqz_sos(sos,worN=grid)
            got = [r[which+"_gain"] for r in report["response"]]
            max_gain = max(max_gain,np.max(np.abs(np.abs(h)-got)))
    assert max_signal < 1e-12 and max_gain < 1e-12
    print(f"SciPy sosfilt: ideal + quantized-coefficient linear tracks, 128-sample impulse "
          f"and 257 seeded samples, max absolute error {max_signal:.4g}.")
    print(f"SciPy freqz_sos: 257 DC-to-Nyquist grid points, max absolute gain error {max_gain:.4g}.")


if __name__ == "__main__":
    exact_checks()
    scipy_checks()
