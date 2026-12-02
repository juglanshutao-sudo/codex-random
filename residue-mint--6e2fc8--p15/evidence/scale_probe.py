"""Repeatable scale check. Timings depend on machine and simultaneous load."""
from pathlib import Path
import platform
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from certificate import checked
from gaps import GapIndex
from mint import build, query

a, b = 5003, 5011
start = perf_counter()
cert = build([2*a, 2*b])
built = perf_counter()
checked(cert)
index = GapIndex(cert, "ambient")
verified = perf_counter()
f = a*b-a-b
g = (a-1)*(b-1)//2
assert (index.frobenius, index.genus) == (f, g)
order = 10**90
selected = index.select(order)
assert selected["value"] == 2*(order-g)-1
assert index.interval(0, 10**100)["count"] == 5*10**99 + g
selected_at = perf_counter()
for n in range(10**90, 10**90 + 512, 2):
    witness = query(cert, n)
    assert sum(c*q for c, q in witness["terms"]) == n
print(platform.python_implementation(), platform.python_version(), platform.system(), platform.machine())
print("normalized coins", a, b, "residues", len(cert["minima"]), "known F", f, "genus", g)
print("original lattice step 2, verified interval through 10^100 and gap order 10^90")
print(f"build {built-start:.6f}s, check/index {verified-built:.6f}s, "
      f"two gap queries {selected_at-verified:.6f}s, 256 constructive queries {perf_counter()-selected_at:.6f}s")
