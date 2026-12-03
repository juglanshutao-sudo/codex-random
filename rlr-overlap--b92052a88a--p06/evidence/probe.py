"""V0: measure how much a single-day-count policy confuses interpolation with gaps."""
from pathlib import Path
from itertools import groupby
import json

data = Path(__file__).resolve().parents[1] / 'data'
stations = {}
for station in ('10', '12'):
    records = {}
    for line in (data / f'{station}.rlrdata').read_text().splitlines():
        date, level, days, flags = line.split(';')
        records[date.strip()] = (int(level), int(days), flags.strip())
    stations[station] = records
dates = sorted(set.intersection(*(set(records) for records in stations.values())))
result = {}
for mode in ('no_interpolation', 'allow_interpolation'):
    common = []
    for date in dates:
        rows = [records[date] for records in stations.values()]
        common.append(all(level != -99999 and flags == '000' and
                          (days == 0 or (mode == 'allow_interpolation' and days == 99))
                          for level, days, flags in rows))
    runs = [len(list(group)) for ok, group in groupby(common) if ok]
    result[mode] = dict(common=sum(common), longest=max(runs, default=0))
print(json.dumps({'counts_99': {s: sum(r[1] == 99 for r in records.values())
                                for s, records in stations.items()},
                  'tested_months': len(dates), 'comparison': result}, indent=2))
