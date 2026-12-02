"""Independently classify recorded numeric size/duration differences, without importing the simulator."""
from pathlib import Path
import collections
import gzip
import json
import sys
for path in map(Path,sys.argv[1:]):
    data=json.load(gzip.open(path,'rt'))
    groups=collections.defaultdict(collections.Counter)
    for row in data['records']:
        a,b=row['edge'],row['interior']
        eligible=a['size']>0 and b['size']>0 and a['size']!=b['size'] and a['duration']!=b['duration']
        inverse=eligible and (a['size']-b['size'])*(a['duration']-b['duration'])<0
        assert inverse==(row['order']=='discordant')
        groups[row['side']].update({'eligible':int(eligible),'inverse':int(inverse),'all':1})
    print(path)
    for n,v in groups.items():
        print(f'{n}: {v["inverse"]}/{v["eligible"]} ({v["inverse"]}/{v["all"]} all)')
    print('sizes meeting 2% =',sum(v['eligible'] and 50*v['inverse']>=v['eligible'] for v in groups.values()))
