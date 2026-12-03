"""Independent black-box reproduction. Run in the P08 project directory."""
import csv
from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/usgs-01491000.csv"
cli = ROOT / "yearbook.py"
snapshot = tempfile.TemporaryDirectory()
if len(sys.argv) == 2:
    relative = f"projects/{ROOT.name}/yearbook.py"
    frozen = subprocess.check_output(["git", "-C", str(ROOT), "show", sys.argv[1] + ":" + relative])
    cli = Path(snapshot.name) / "yearbook.py"
    cli.write_bytes(frozen)


def invoke(path, grid):
    return subprocess.run([sys.executable, str(cli), str(path),
                           "--percent", grid], capture_output=True, text=True)


def ascending(values, percentage):
    position = (len(values) + 1) * (1 - percentage / 100) - 1
    rank = min(len(values) - 1, max(0, position))
    i = int(rank)
    if i == len(values) - 1:
        return values[i]
    return values[i] + (rank - i) * (values[i + 1] - values[i])


annual = defaultdict(dict)
with SOURCE.open() as stream:
    for row in csv.DictReader(stream):
        d = date.fromisoformat(row["time"])
        group = annual[d.year + (d.month >= 10)]
        assert d not in group and row["approval_status"] == "Approved"
        group[d] = Fraction(row["value"])
full = {y: sorted(ds.values()) for y, ds in annual.items()
        if len(ds) == (date(y, 10, 1) - date(y - 1, 10, 1)).days}
pooled = sorted(v for a in full.values() for v in a)
doc = json.loads(invoke(SOURCE, "0,10,50,90,100").stdout)
print("eligible", sorted(full), "pooled", len(pooled))
for item in doc["curves"]:
    p = Fraction(item["exceedance_percent"])
    per_year = {y: ascending(a, p) for y, a in full.items()}
    expected = ascending(pooled, p), statistics.median(per_year.values())
    assert expected == (Fraction(item["period"]), Fraction(item["typical"]))
    assert per_year == {int(k): Fraction(v) for k, v in item["annual"].items()}
    print("p, period, typical =", p, *expected)
with tempfile.TemporaryDirectory() as work:
    path = Path(work) / "daily.csv"
    for token in ("0", "1__0", "1E+9999999", "-0.5"):
        with path.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("station", "unit", "date", "flow"))
            for i in range(366):
                d = date(2023, 10, 1) + timedelta(days=i)
                writer.writerow(("A", "m3/s", d, token if i < 183 else "2"))
        process = invoke(path, "50")
        if process.returncode == 0:
            output = json.loads(process.stdout)
            result = (output["curves"][0]["period"], output["ledger"][0]["leap_day"])
        else:
            result = process.stderr.strip().splitlines()[-1]
        print("token", token, "status", process.returncode, "result", result)

if len(sys.argv) == 1:
    measured = json.loads(subprocess.check_output([sys.executable, str(cli), str(SOURCE),
                                                   "--threshold", "100"], text=True))
    ct = measured["threshold_exceedance"][0]
    days = sum(value >= 100 for value in pooled)
    equal = pooled.count(100)
    assert (ct["period"]["at_least_days"], ct["period"]["equal_days"]) == (days, equal)
    rates = []
    for y, a in full.items():
        head = sum(v >= 100 for v in a)
        assert ct["annual"][str(y)]["at_least_days"] == head
        rates.append(Fraction(100 * head, len(a)))
    assert abs(Fraction(ct["typical_percent"]) - statistics.median(rates)) < Fraction(1, 2_000_000)
    print("threshold 100", days, equal, len(pooled), "percent median", ct["typical_percent"])
    start = date(2023, 10, 1)
    text = "station,unit,date,flow\n" + "".join(
        f"T,m3/s,{start + timedelta(days=i)},{(-1,0,2)[i % 3]}\n" for i in range(366))
    with tempfile.TemporaryDirectory() as folder:
        signedfile = Path(folder) / "signed.csv"
        signedfile.write_text(text)
        run = subprocess.run([sys.executable, str(cli), str(signedfile), "--signed",
                              "--threshold=-1,0,1"], capture_output=True, text=True, check=True)
    obj = json.loads(run.stdout)
    check = [(t["period"]["at_least_days"], t["period"]["equal_days"])
             for t in obj["threshold_exceedance"]]
    assert check == [(366,122),(244,122),(122,0)] and obj["ledger"][0]["negative_days"] == 122
    print("signed leap WY negative days", obj["ledger"][0]["negative_days"], "counts", check)
