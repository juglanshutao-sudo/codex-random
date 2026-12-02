import csv,gzip,itertools,json,sys
from pathlib import Path
path=Path(sys.argv[1]); p=json.loads((path/'protocol.json').read_text())
keys=('penalty','cap','pulse_level','duration','seed')
with gzip.open(path/'observations.csv.gz','rt') as f: seen=[tuple(float(r[k]) for k in keys) for r in csv.DictReader(f)]
expected=set(itertools.product(p['penalty_grid'],p['cap_grid'],p['pulse_levels'],p['duration_grid'],range(p['seed_start'],p['seed_start']+p['seed_count'])))
assert len(seen)==len(set(seen))==len(expected)==5184 and set(seen)==expected
assert p['loss']=='capped_squared' and p['condition']=='artifact' and not {'penalty','cap','decision_rule'} & p.keys()
print('Sweep protocol equals all 5184 distinct observed tuples. Loss and scoring condition match. Primary-only fields removed.')
