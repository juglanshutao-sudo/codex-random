"""Independent pre-fit feasibility probe. Emits aggregate counts only."""
import csv
from collections import defaultdict
from datetime import date, datetime
from hashlib import md5
import json
from pathlib import Path
import sys

path = Path(sys.argv[1])
digest = md5(path.read_bytes()).hexdigest()
if digest != '8de0003e4c82f66879859f9594fe068b':
    sys.exit('source MD5 mismatch')
cut = date(2024, 1, 1)
train = defaultdict(set)
catalog = set()
held = []
train_rows = wrong_format_failures = 0
with path.open(encoding='utf-8-sig', newline='') as f:
    for row in csv.DictReader(f):
        day = datetime.strptime(row['borrow_date'], '%m/%d/%Y').date()
        assert day.month == int(row['month'])
        assert ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'][day.weekday()] == row['day_of_week']
        try:
            datetime.strptime(row['borrow_date'], '%d/%m/%Y')
        except ValueError:
            wrong_format_failures += 1
        reader, item = row['user_id'], row['book_id']
        if day < cut:
            train_rows += 1
            train[reader].add(item)
            catalog.add(item)
        else:
            held.append((reader, item))
pairs = sum(len(h)*(len(h)-1)//2 for h in train.values())
warm_eligible = sum(u in train and i in catalog and i not in train[u] for u,i in held)
passed = bool(train_rows and held and warm_eligible and pairs <= 2_000_000)
print(json.dumps(dict(md5=digest, cutoff=str(cut), rows_date_verified=train_rows+len(held),
    day_first_unparseable=wrong_format_failures, train=train_rows, held=len(held),
    train_readers=len(train), train_items=len(catalog), pair_instances=pairs,
    warm_eligible_events=warm_eligible, feasible=passed), indent=2))
sys.exit(0 if passed else 1)
