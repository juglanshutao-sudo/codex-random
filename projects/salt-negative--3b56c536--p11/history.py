"""Independent coordinate-set replay checker and canonical archive codec."""
import gzip
import json
from pathlib import Path

from growth import seed_cells

MAX_UNCOMPRESSED = 4_000_000


def validate(r):
    def check(condition, message):
        if not condition:
            raise ValueError(message)
    def integer(x, lo=0):
        return type(x) is int and x >= lo
    check(isinstance(r, dict) and r.get("format") == "salt-negative/1", "unsupported growth record")
    required = ("edition","mask","size","target","budget","step_cap","attempts","walk_steps","fates","status","seeds","events")
    check(all(k in r for k in required), "missing record fields")
    check(r.get("score","evaporite") in ("evaporite","nocturne"), "unknown pigment score")
    check(r["size"] == [150,180] and r["mask"] in ("fault","caldera","shoals"), "unknown grid or mask")
    check(integer(r["edition"]) and integer(r["target"],1) and integer(r["budget"]) and
          integer(r["step_cap"],1) and integer(r["attempts"]) and integer(r["walk_steps"]), "invalid run settings")
    check(isinstance(r["events"],list) and isinstance(r["seeds"],list) and r["seeds"], "invalid cell lists")
    cells = set()
    for i,row in enumerate(r["seeds"] + r["events"]):
        is_seed = i < len(r["seeds"])
        check(isinstance(row,list) and len(row)==(2 if is_seed else 4) and
              all(type(v) is int for v in row), f"malformed row {i}")
        x,y = row[:2]
        check(2 <= x < 148 and 2 <= y < 178, f"outside printing area at row {i}")
        check((x,y) not in cells, f"duplicate cell at row {i}")
        if not is_seed:
            px,py=row[2:]
            check((px,py) in cells and abs(x-px)+abs(y-py)==1, f"invalid parent at row {i}")
        cells.add((x,y))
    check({tuple(cell) for cell in r["seeds"]} == set(seed_cells(r["mask"])),
          "seed geometry differs from named mask")
    fates=r["fates"]
    check(isinstance(fates,dict) and set(fates)=={"attached","escaped","timed_out"} and
          all(integer(n) for n in fates.values()),"invalid walker fates")
    n, target = len(r["events"]), r["target"]
    check(n == fates["attached"] and sum(fates.values()) == r["attempts"] <= r["budget"],
          "attempt accounting mismatch")
    check(r["walk_steps"] <= r["step_cap"]*r["attempts"], "step bound exceeded")
    check((n == target and r["status"] == "complete") or
          (n < target and r["status"] == "partial" and r["attempts"] == r["budget"]),
          "inconsistent completion status")
    if "launches" in r:
        launches = r["launches"]
        check(isinstance(launches,list) and len(launches)==r["attempts"], "launch ledger length mismatch")
        counts, total_steps = [0,0,0], 0
        for i,row in enumerate(launches):
            check(isinstance(row,list) and len(row)==4 and all(type(v) is int for v in row),
                  f"malformed launch {i}")
            fate, steps, x, y = row
            check(fate in (0,1,2) and 0 <= steps <= r["step_cap"] and -15 <= x <= 164
                  and -15 <= y <= 194, f"invalid launch ending {i}")
            if fate == 0:
                event = counts[0]
                check(event < n and r["events"][event][:2] == [x,y], f"launch attachment mismatch at {i}")
            if fate == 2:
                check(steps == r["step_cap"], f"early timeout at launch {i}")
            counts[fate] += 1
            total_steps += steps
        check(counts == [fates[k] for k in ("attached","escaped","timed_out")] and
              total_steps == r["walk_steps"], "launch ledger totals mismatch")
    return len(cells)


def write(path, record):
    validate(record)
    payload = json.dumps(record,sort_keys=True,separators=(",",":")).encode()
    with Path(path).open("wb") as out:
        with gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0,compresslevel=9) as archive:
            archive.write(payload)


def read(path):
    with gzip.open(path,"rb") as archive:
        payload = archive.read(MAX_UNCOMPRESSED + 1)
    if len(payload) > MAX_UNCOMPRESSED:
        raise ValueError("growth record exceeds 4 MB limit")
    r = json.loads(payload)
    validate(r)
    return r
