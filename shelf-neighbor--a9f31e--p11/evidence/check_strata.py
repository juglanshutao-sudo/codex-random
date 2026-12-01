"""Independent aggregate denominator audit from the original Ibrahim export."""
from collections import Counter, defaultdict
import csv
from datetime import datetime, date
from hashlib import md5
import json
from pathlib import Path
import sys

raw = Path(sys.argv[1])
if md5(raw.read_bytes()).hexdigest() != '8de0003e4c82f66879859f9594fe068b':
    sys.exit('wrong source file')
catalog = defaultdict(set)
baskets = defaultdict(set)
future = []
with raw.open(encoding='utf-8-sig', newline='') as f:
    for row in csv.DictReader(f):
        t = datetime.strptime(row['borrow_date'], '%m/%d/%Y').date()
        u, i = row['user_id'], row['book_id']
        if t < date(2024, 1, 1):
            catalog[i].add(u)
            baskets[u].add(i)
        else:
            future.append((u,i))
# Independently look for a witness reader in the intersection of two title audiences.
counts = Counter()
bands = Counter()
for u,i in future:
    n = len(catalog[i])
    h = baskets[u]
    band = next(label for limit,label in [(0,'absent'),(1,'1'),(4,'2-4'),(19,'5-19'),(float('inf'),'20+')] if n<=limit)
    bands[band] += 1
    if n==0:
        group='outside_training_catalog'
    elif i in h:
        group='already_borrowed'
    elif not h:
        group='cold_catalog_candidate'
    elif any(not catalog[i].isdisjoint(catalog[seed]) for seed in h):
        group='warm_with_edge'
    else:
        group='warm_without_edge'
    counts[group] += 1
reported = json.loads(Path(sys.argv[2]).read_text())['strata']
for key,table in [('reach',counts),('target_training_readers',bands)]:
    want = {k:row['events'] for k,row in reported[key].items()}
    if dict(table) != want or sum(table.values()) != len(future):
        sys.exit(f'{key} denominator mismatch')
print(f'{len(future)} events; both independent partitions agree')
