"""Manual oracle for a single ordered ring; no text parser in V0."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from topology import make_stitch, work, close

prev = [make_stitch(1, i, "ring", [], {}) for i in range(1, 5)]
out = []
cursor = 0
for op in ("inc", "dec", "sc"):
    cursor = work(2, prev, cursor, out, op, {})
close(out)
assert cursor == 4
assert [s["parents"] for s in out] == [["1.1"], ["1.1"], ["1.2", "1.3"], ["1.4"]]
assert out[-1]["next"] == "2.1"
for s in out:
    print(s["id"], s["op"], "<-", ",".join(s["parents"]), "next", s["next"])
print("4/4 consumed, 4 made; marker closes at 2.1")
