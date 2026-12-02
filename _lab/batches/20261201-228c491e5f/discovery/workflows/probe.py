"""Synthetic, deliberately narrow numerical checks. No project entry point."""

from collections import Counter
from datetime import datetime, timedelta
from fractions import Fraction
from hashlib import sha256
import itertools
import math
from pathlib import Path
import subprocess
import tempfile


# Can the system utility independently confirm a stream digest for a named file,
# and can a size-preserving mutation invalidate it?
with tempfile.TemporaryDirectory() as directory:
    file = Path(directory, "来件 100%.dat")
    original = bytes(range(256)) * 4096
    file.write_bytes(original)
    expected = sha256(original).hexdigest()
    system_digest = subprocess.check_output(["sha256sum", str(file)], text=True).split()[0]
    assert system_digest == expected
    with file.open("r+b") as file_obj:
        file_obj.seek(511)
        file_obj.write(b"X")
    changed = sha256(file.read_bytes()).hexdigest()
    assert expected != changed and file.stat().st_size == len(original)
    print("P05", f"size={file.stat().st_size}", f"sha256={expected}", f"changed={changed}")

# One service day, no DST. Look at two fixed departures.
friday = datetime(2026, 12, 4)
arrival = friday + timedelta(hours=24, minutes=7)
departures = [friday + timedelta(hours=24, minutes=m) for m in (9, 12)]
eligible = [t for t in departures if t >= arrival + timedelta(minutes=4)]
assert eligible == [datetime(2026, 12, 5, 0, 12)]
print("P06", f"arrival={arrival.isoformat()}", f"waits={[int((t-arrival).total_seconds()) for t in departures]}",
      f"minimum=240s first_feasible={eligible[0].isoformat()}")

# Count one given election in two independently specified frames; no tabulator.
fixture = ["A"] * 5 + ["B"] * 4 + ["CB"] * 2 + ["C"]
first = Counter(ranking[0] for ranking in fixture)
second = Counter(next((c for c in ranking if c in "AB"), "-") for ranking in fixture)
assert first == {"A": 5, "B": 4, "C": 3} and second == {"A": 5, "B": 6, "-": 1}
assert sum(first.values()) == sum(second.values()) == 12
print("P07", f"round1={dict(first)}", f"round2={dict(second)}", "active=11 threshold=6")

# Six possible trays; compare exact rational tails on both sides of a cutoff.
patterns = set("".join(p) for pair in ("AAB", "BBA") for p in itertools.permutations(pair))
print("P08", f"orders={sorted(patterns)}")
assert len(patterns) == 6
for n, k in ((5, 4), (12, 7), (12, 8)):
    tail = sum(Fraction(math.comb(n, x) * 2**(n-x), 3**n) for x in range(k, n+1))
    print("P08", f"{k}/{n} tail={tail} p={float(tail):.8f} significant={tail <= Fraction(1,20)}")
    assert (tail <= Fraction(1,20)) == (k != 7)
