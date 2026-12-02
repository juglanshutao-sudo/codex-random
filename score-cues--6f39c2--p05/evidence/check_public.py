"""Verify the externally hosted publisher sample and selected hand-checked entries."""
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import sys

if len(sys.argv) != 2:
    sys.exit("Usage: python3 evidence/check_public.py ActorPreludeSample.mxl")
source = Path(sys.argv[1])
digest = hashlib.sha256(source.read_bytes()).hexdigest()
assert digest == "1f78314a90f8c6dfbd516663264a4db004970129996b8f686e5bb5ab6e5479b7", digest
base = Path(__file__).resolve().parent.parent
raw = subprocess.check_output([sys.executable, "-B", str(base/"score_cues.py"), str(source)])
assert raw == (base/"evidence/prelude-entrances.csv").read_bytes()
rows = list(csv.DictReader(io.StringIO(raw.decode())))
assert len(rows) == 44
at_a = {r["part_id"]: r for r in rows if r["mark"] == "A"}
assert len(at_a) == 22 and {r["mark_measure"] for r in at_a.values()} == {"19"}
assert [(at_a[k]["entry_measure"], at_a[k]["entry_q"], at_a[k]["silent_bars"]) for k in ("P3","P18")] == [
    ("25","0","6"), ("23","0","4")]
assert [at_a[k]["entry_measure"] for k in ("P1","P2","P15","P21")] == ["38","27","33","24"]
print("publisher MXL SHA-256", digest)
print("22 parts × 2 rehearsal sections = 44 rows; complete CSV byte match")
print("A @ measure 19; Oboes @ 25+0 after 6 silent bars; Violin I @ 23+0 after 4 silent bars")
print("Piccolo @ 38; Flutes @ 27; Percussion 1 @ 33; Violoncello @ 24")
