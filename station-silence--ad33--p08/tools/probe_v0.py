"""Independent small-fixture oracle: read slot bytes, scan dates, compare manual ledger."""
from calendar import monthrange
from collections import Counter
from datetime import date, timedelta
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
real = {}
for item in json.loads((root / "examples/noaa/sources.json").read_text()):
    path = root / "examples/noaa" / item["url"].rsplit("/", 1)[1]
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    assert digest == item["sample_sha256"]
    counts = {"PRCP": Counter(), "TMAX": Counter()}
    for line in raw.splitlines():
        assert len(line) == 269
        year, month = int(line[11:15]), int(line[15:17])
        for day in range(monthrange(year, month)[1]):
            value, qflag = int(line[21+day*8:26+day*8]), line[27+day*8:28+day*8]
            stat = counts[line[17:21].decode()]
            stat["days"] += 1
            stat["missing"] += value == -9999
            stat["flagged"] += qflag != b" "
            stat["zero"] += value == 0
    assert all(c["days"] == 91 for c in counts.values())
    real[path.stem] = {"sha256": digest, "per_element": counts}

observed = {}
for path in sorted((root / "examples/hand").glob("*.dly")):
    for line in path.read_bytes().splitlines():
        for i in range(31):
            key = date(int(line[11:15]), int(line[15:17]), i+1)
            slot = line[21+i*8:29+i*8]
            observed[key, path.stem[-1]] = int(slot[:5]) != -9999 and slot[6:7] == b" "
days = [date(2023,12,29) + timedelta(days=d) for d in range(6)]
ledger = [(str(d), "".join(s for s in "ABC" if not observed[d,s])) for d in days]
assert [members for _,members in ledger] == ["A", "A", "AB", "ABC", "AB", "B"]
gaps = {}
for s in "ABC":
    present = [s in members for _,members in ledger]
    gaps[s] = []
    for missing, group in groupby(enumerate(present), key=lambda row: row[1]):
        indices = [idx for idx,_ in group]
        if missing:
            a,b = indices[0], indices[-1]
            gaps[s].append([str(days[a]),str(days[b]),len(indices),a==0,b==len(days)-1])
assert gaps == {"A":[["2023-12-29","2024-01-02",5,True,False]],"B":[["2023-12-31","2024-01-03",4,False,True]],"C":[["2024-01-01","2024-01-01",1,False,False]]}
print(json.dumps({"noaa":real, "hand_daily":ledger, "hand_gaps":gaps}, indent=2))
