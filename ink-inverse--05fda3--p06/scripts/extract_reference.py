"""Make a marked derivative of CGATS/GRACoL TR 006-2007, preserving source IDs."""
import csv
import hashlib
import sys
from pathlib import Path

source = Path(sys.argv[1] if len(sys.argv)>1 else '/usr/share/color/icc/TR006.ti3')
if hashlib.sha256(source.read_bytes()).hexdigest() != '6f78251a2e632ce937d71eae83f4db6e5b56d259ebb55e895969a109748c2717':
    raise SystemExit('Unexpected edition; this extractor requires the archived TR006.ti3 checksum.')
lines = [line.strip() for line in source.read_text().splitlines()]
keys = lines[lines.index('BEGIN_DATA_FORMAT') + 1].split()
seen = set()
with (Path(__file__).resolve().parents[1]/'examples/tr006/patches.csv').open('w', newline='') as file:
    out = csv.writer(file)
    out.writerow(['condition','patch','role','first_pct','second_pct','L','a','b'])
    for s in lines[lines.index('BEGIN_DATA') + 1:lines.index('END_DATA')]:
        row = dict(zip(keys,s.split()))
        if float(row['CMYK_Y']) or float(row['CMYK_K']):
            continue
        xy = tuple(float(row[k]) for k in ('CMYK_C','CMYK_M'))
        if xy in seen:
            continue  # duplicates in a characterization file do not establish independent print runs
        seen.add(xy)
        role = 'fit' if set(xy) <= {0,20,40,70,100} else 'holdout'
        out.writerow(['tr006-cm',row['SAMPLE_ID'],role,*xy,*(row[k] for k in ('LAB_L','LAB_A','LAB_B'))])
