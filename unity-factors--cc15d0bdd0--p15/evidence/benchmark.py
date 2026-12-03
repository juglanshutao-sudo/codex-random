"""Time the solver and independent verifier on known-answer families."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import sys
import tracemalloc
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unity import factor
from verify import validate


def families(suite):
    if suite == "zero":
        for k in (0, 64, 128, 256, 384):
            yield f"shift-{k}", [0]*k + [1, 1, 1], [1, 10**9], [(3, 1)], [0]*k + [1]
    else:
        for n in (576, 2304, 9216):
            k = n // 6
            values = [1]+[0]*(k-1)+[-1]+[0]*(k-1)+[1]
            yield f"Phi-{n}", values, [n,n], [(n,1)], [1]
        for d in (32, 64, 128):
            # A root of x^d+2 has modulus 2^(1/d) > 1.
            values = [2]+[0]*(d-1)+[1]
            yield f"no-roots-{d}", values, [1,10**9], [], values
        for d in (32, 64, 128):
            # y^2+y+2 has two conjugate roots of modulus sqrt(2), y=x^(d/2).
            # Largest coefficient is tied with the sum of the others.
            values = [2]+[0]*(d-1)+[1]
            values[d//2] = 1
            yield f"balanced-{d}", values, [1,10**9], [], values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=["zero","shape"])
    parser.add_argument("--memory", action="store_true", help="also measure peak Python allocations on a separate pass")
    args = parser.parse_args()
    rows = []
    for case, values, orders, expected, residual in families(args.suite):
        spec = {"coefficients":values, "orders":orders}
        samples = []
        for _ in range(3):
            start = perf_counter()
            cert = factor(spec)
            mid = perf_counter()
            validate(spec, cert)
            end = perf_counter()
            assert [(e["order"],e["multiplicity"]) for e in cert["factors"]] == expected
            assert list(map(int,cert["cofactor"])) == residual
            samples.append([round(mid-start,8), round(end-mid,8)])
        rows.append({"case":case,"degree":len(values)-1,"nonzero":sum(bool(x) for x in values),
                     "orders":orders,"extract_s":median(t[0] for t in samples),
                     "verify_s":median(t[1] for t in samples),"samples_s":samples})
        if args.memory:
            tracemalloc.start()
            measured = factor(spec)
            validate(spec, measured)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            rows[-1]["peak_python_bytes"] = peak
            rows[-1]["compact_certificate_json_bytes"] = len(json.dumps(measured,separators=(",",":")))
    print(json.dumps({"python":platform.python_version(),"suite":args.suite,
                      "repeats":3,"rows":rows},indent=2))


if __name__ == "__main__":
    main()
