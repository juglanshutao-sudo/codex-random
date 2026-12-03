"""Compare SD by PS against existence of any SD improvement, per archived profile."""
import csv, sys
from pathlib import Path
from collections import Counter

project = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(project))
from mechanism import parse, random_priority, eating

stats = Counter()
with (project/'evidence/census4/profiles.csv').open() as data:
    for row in csv.DictReader(data):
        profile = parse(row['rankings'].split())
        old = random_priority(profile)
        new,_ = eating(profile)
        weak = True
        for i,ranks in enumerate(profile):
            delta = 0
            for seat in ranks:
                delta += new[i][seat]-old[i][seat]
                if delta<0:
                    weak = False
                    break
            if not weak:
                break
        same = old==new
        category = 'equal' if same else 'PS-dominates' if weak else 'neither'
        stats[(bool(int(row['rsd_cycle'])), category)] += 1
for label,count in sorted(stats.items()):
    print('RSD-cycle',*label,count)
assert sum(stats.values())==24**3
assert stats[False,'PS-dominates']==0
