"""Inject known defects into the pinned upstream data, then compare three audits."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

PROGRAM = Path(__file__).resolve().parents[1] / "epw_gaps.py"
DIGEST = "aa7edb5eb1adb620c703932f8b9457a092ba232a31ec47e185803b132aff2906"
COLS = {"dry_bulb": (6,99.9), "global_horizontal": (13,9999), "wind_speed": (21,999)}


def encode(rows):
    output = io.StringIO(newline="")
    csv.writer(output,lineterminator="\n").writerows(rows)
    return output.getvalue().encode("ascii")


def inject(source, seed):
    rng = random.Random(seed)
    # Four distinct days, disjoint actions. The deletion can cross an arbitrary day boundary.
    days = rng.sample(range(3, 360), 4)
    removed = list(range(days[0] * 24 + 22, days[0] * 24 + 26))
    repeated = list(range(days[1] * 24, days[1] * 24 + 4))
    multi = list(range(days[2] * 24 + 9, days[2] * 24 + 12))
    bad = days[3] * 24
    truth, output = {}, list(source[:8])
    for i, original in enumerate(source[8:]):
        row = list(original)
        slot = f"{int(row[1]):02}/{int(row[2]):02} H{int(row[3]):02}"
        if i in removed:
            truth.update({(slot,name): "absent" for name in COLS})
            continue
        if i in repeated:
            output.append(row.copy())
            truth.update({(slot,name): "duplicate" for name in COLS})
        if i in multi:
            row[6] = "99.9"
            row[13] = "10000"  # above the nominal threshold
            truth[(slot,"dry_bulb")] = truth[(slot,"global_horizontal")] = "sentinel"
        if i == bad:
            row[21] = " "
            truth[(slot,"wind_speed")] = "blank"
        if i == bad + 1:
            row[21] = "-1"
            truth[(slot,"wind_speed")] = "invalid"
        output.append(row)
    return truth, output


def evaluate(actual, truth):
    right = sum(truth.get(k) == v for k,v in actual.items())
    return dict(correct=right, missed=len(truth)-right, spurious=len(actual)-right)


def trial(source, seed, folder):
    truth, data = inject(source, seed)
    # Same count before and after paired deletions and repeats: a row-count guard stays quiet.
    count_delta = len(data)-len(source)
    assert count_delta == 0
    simple = {}
    for row in data[8:]:
        slot = f"{int(row[1]):02}/{int(row[2]):02} H{int(row[3]):02}"
        for name,(column,threshold) in COLS.items():
            try:
                value = float(row[column])
            except ValueError:
                continue
            if value >= threshold:
                simple[(slot,name)] = "sentinel"
    epw = folder/"altered.epw"
    epw.write_bytes(encode(data))
    cmd = [sys.executable, "-B", str(PROGRAM), str(epw), "--fields", ",".join(COLS),
           "--format", "repair-csv"]
    csv_text = subprocess.check_output(cmd,text=True)
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    audited = {(r["slot"], f): why for r in rows for f,why in json.loads(r["reasons_json"]).items()}
    # Trace every locator back to the independent raw EPW, including adjacent edges of absent runs.
    originals = data
    for r in rows:
        refs = json.loads(r["source_rows_json"])
        for ref in refs:
            row = originals[ref["line"]-1]
            slot = f"{int(row[1]):02}/{int(row[2]):02} H{int(row[3]):02}"
            assert slot == r["slot"] and ref["year"] == int(row[0])
            assert all(row[COLS[name][0]]==v for name,v in ref["raw"].items())
        if not refs:
            assert int(r["previous_lines"]) + 1 == int(r["next_lines"])
    ranks = [int(r["window_rank"]) for r in rows]
    impacts = {int(r["window_rank"]):int(r["window_affected_field_hours"]) for r in rows}
    assert ranks == sorted(ranks)
    assert list(impacts.values()) == [12,12,6,1,1]
    assert audited == truth
    return dict(seed=seed, altered_sha256=hashlib.sha256(epw.read_bytes()).hexdigest(),
                altered_rows=len(data)-8, source_row_count_delta=count_delta,
                truth=dict(sorted(Counter(truth.values()).items())), affected_slots=len(rows),
                repair_window_impacts=list(impacts.values()), row_count=evaluate({},truth),
                threshold_scan=evaluate(simple,truth), repair_csv=evaluate(audited,truth))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phoenix",type=Path)
    args=parser.parse_args()
    raw=args.phoenix.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        parser.error("Phoenix EPW digest differs from pinned sample")
    source=list(csv.reader(io.StringIO(raw.decode("ascii"))))
    with tempfile.TemporaryDirectory() as tmp:
        results=[trial(source,s,Path(tmp)) for s in (17,31,73)]
    print(json.dumps(dict(source_sha256=DIGEST, trials=results),indent=2))
