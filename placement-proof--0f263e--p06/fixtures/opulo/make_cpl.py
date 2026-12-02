"""Controlled comparison against real positions. Hand-specified independent +90° mapping."""
from pathlib import Path
import csv

base = Path(__file__).parent
with (base/'cpl.csv').open('w',newline='',encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for line in (base/'ftp-top.pos').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        ref,value,package,x,y,angle,side=line.split()
        u, v, a = 120-float(y), 5+float(x), (90+float(angle))%360
        if ref=='D2':
            a = (a + 90)%360
        if ref=='R10':
            u += 0.5
        w.writerow([ref,f'{u:.4f}',f'{v:.4f}','Top',a])
