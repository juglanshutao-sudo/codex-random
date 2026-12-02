"""Offline extraction: pass the published UCI 851 ZIP as a positional argument."""
import csv
from datetime import datetime
import hashlib
import io
from pathlib import Path
import sys
import zipfile

EXPECTED = 'd82d28b33780ff1582507fcf08ae764ff648af459d58234370c551e62aadeaef'
out = Path(__file__).resolve().parents[1] / 'examples'
archive = Path(sys.argv[1])
if hashlib.sha256(archive.read_bytes()).hexdigest() != EXPECTED:
    raise SystemExit("Unexpected UCI archive checksum")
with zipfile.ZipFile(archive) as z, z.open("Steel_industry_data.csv") as f:
    data = {}
    for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
        moment = datetime.strptime(row["date"], "%d/%m/%Y %H:%M")
        day = moment.date().isoformat()
        tick = moment.hour * 4 + moment.minute // 15
        if tick in data.setdefault(day, {}):
            raise ValueError("Repeated quarter-hour")
        data[day][tick] = row["Usage_kWh"]
days = sorted(data)[:21]
for name, chosen in [('train', days[:14]), ('holdout', days[14:])]:
    with (out / f'steel-{name}.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('sequence', 'tick', 'value'))
        for day in chosen:
            assert set(data[day]) == set(range(96))
            for tick, reading in sorted(data[day].items()):
                writer.writerow((day, tick, reading))
