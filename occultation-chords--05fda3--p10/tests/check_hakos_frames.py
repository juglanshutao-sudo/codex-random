"""Rebuild the tutorial's 800 frame edges from the pinned original JD file."""
import argparse
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('jd_file',type=Path)
p.add_argument('event',type=Path)
args=p.parse_args()
expected='af6a2c0818095441f4849f3c648bb9032ca8b02aa66f188ba4e839f9b27cf53e'
data=args.jd_file.read_bytes()
digest=hashlib.sha256(data).hexdigest()
if digest!=expected:
    p.exit(2,'JD file differs from pinned tutorial input\n')
event=json.loads(args.event.read_text(),parse_float=Decimal)
epoch=Decimal(int(datetime.fromisoformat(event['epoch_utc']).timestamp()))
actual=next(s for s in event['stations'] if s['id']=='Hakos')['live_s']
edges=[]
for line in data.decode().splitlines():
    jd,flux=map(Decimal,line.split())
    mid=(jd-Decimal('2440587.5'))*86400-epoch
    edges.append([mid-Decimal('.5'),mid+Decimal('.5')])
if len(actual)!=len(edges):
    p.exit(1,'frame count differs\n')
error=max(abs(a-b) for pair_a,pair_b in zip(actual,edges) for a,b in zip(pair_a,pair_b))
print(f'sha256={digest} frames={len(edges)} edges={2*len(edges)} max_edge_error_s={error}')
if error!=0:
    p.exit(1,'frame reconstruction differs\n')
