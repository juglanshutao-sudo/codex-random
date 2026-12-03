"""Check traces against Python struct's specified IEEE binary32/binary16 conversions."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import struct

def narrow(value, fmt):
    return struct.unpack(">"+fmt, struct.pack(">"+fmt, value))[0]

def main():
    g, p, q = 48, 11, 24
    counts = {"matches": 0, "minus_one": 0, "plus_one": 0}
    # Two consecutive target cells switch midpoint parity; include both binade edges.
    for cell in [0, 1, 514, 1023]:
        midpoint = Fraction(2049 + 2*cell, 2048)
        for delta in [-2**25, -1, 0, 1, 2**25]:
            x = midpoint + Fraction(delta, 2**g)
            xf = float(x)
            assert Fraction.from_float(xf) == x
            direct = narrow(xf, "e")
            via = narrow(narrow(xf, "f"), "e")
            output = subprocess.check_output([
                sys.executable, "-B", "relay.py", "trace", "--grid-bits", str(g),
                "--q", str(q), "--p", str(p), "--x", str(x), "--json"
            ])
            ans = json.loads(output)
            chain = ans["chains"]["nearest"]
            assert Fraction(ans["direct"]["result"]["value"]) == direct
            assert Fraction(chain["first"]["result"]["value"]) == narrow(xf, "f")
            assert Fraction(chain["second"]["result"]["value"]) == via
            ulps = int((via - direct)*1024)
            assert chain["signed_ulp"] == ulps
            assert ans["chains"]["odd"]["signed_ulp"] == 0
            counts["matches"] += 1
            counts["minus_one"] += ulps == -1
            counts["plus_one"] += ulps == 1
            print(str(x), direct.hex(), via.hex(), ulps)
    print(json.dumps(counts))

if __name__ == "__main__":
    main()
